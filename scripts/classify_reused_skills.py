"""Classify highly reused skills by origin and spread (RQ1, Task 4).

Run: .venv/bin/python scripts/classify_reused_skills.py

Samples the 50 most-reused contents plus 50 more from the rest of the top 1%
(the first 50 by content hash, which is effectively random). Gathers evidence
from the raw tables, joins the hand-assigned codes in
data/analysis/qualitative_codes.csv, and validates them. To code a new sample,
start from a header-only codes file: the script writes the evidence, then stops.
Method, codebook, and case studies are in data/analysis/qualitative_analysis.md.
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
HEAD = 50
SAMPLE = 50
CATALOG_SIZE = 100  # distinct contents in one repository; about the top 1% of repositories
CATEGORIES = ('official_example', 'vendor_guidance', 'community_collection',
              'framework_bundle', 'project_specific', 'template_or_placeholder')


def main():
    con = duckdb.connect()
    con.read_parquet(str(ROOT / 'data/processed/rq1_skill_repository_owners.parquet')).create_view('pairs')
    for table in ('artifacts', 'repos'):
        con.read_parquet(str(ROOT / 'data/raw' / table / '*.parquet')).create_view(table)
    output = ROOT / 'data/analysis'
    con.read_csv(str(output / 'qualitative_codes.csv'), header=True, all_varchar=True).create_view('codes')

    con.execute('''
        CREATE TEMP TABLE ranked AS
        SELECT content_hash,
               count(DISTINCT repository_id) AS repo_count,
               count(DISTINCT owner_id) AS owner_count,
               row_number() OVER (ORDER BY count(DISTINCT repository_id) DESC,
                                  count(DISTINCT owner_id) DESC, content_hash) AS rank
        FROM pairs GROUP BY content_hash
    ''')
    n = con.execute('SELECT count(*) FROM ranked').fetchall()[0][0]
    top1 = -(-n // 100)  # ceil(1% of contents): the Task 3 top-1% group
    con.execute(f'''
        CREATE TEMP TABLE sample AS
        SELECT 'head' AS stratum, * FROM ranked WHERE rank <= {HEAD}
        UNION ALL
        (SELECT 'top1pct_sample', * FROM ranked WHERE rank > {HEAD} AND rank <= {top1}
         ORDER BY content_hash LIMIT {SAMPLE})
    ''')
    if con.execute('SELECT count(*) FROM sample').fetchall()[0][0] != HEAD + SAMPLE:
        raise ValueError('Sample is smaller than expected; check the Task 1 table.')
    con.execute('CREATE TEMP TABLE repo_size AS SELECT repository_id, count(*) AS n_contents FROM pairs GROUP BY 1')
    con.execute('CREATE TEMP TABLE names AS SELECT file_sha AS content_hash, name FROM artifacts WHERE dedup_primary = 1')
    con.execute('''
        CREATE TEMP TABLE files AS
        SELECT file_sha AS content_hash, repo_full_name, path FROM artifacts
        WHERE file_sha IN (SELECT content_hash FROM sample)
    ''')
    con.execute(f'''
        CREATE TEMP TABLE classified AS
        WITH spread AS (
            SELECT p.content_hash,
                   avg((z.n_contents >= {CATALOG_SIZE})::INTEGER) AS catalog_share,
                   first(p.repository_id ORDER BY r.stars DESC NULLS LAST, p.repository_id) AS most_starred_repo,
                   max(r.stars) AS most_starred_repo_stars
            FROM pairs p JOIN repo_size z USING (repository_id)
            JOIN repos r ON r.full_name = p.repository_id
            WHERE p.content_hash IN (SELECT content_hash FROM sample)
            GROUP BY p.content_hash
        ),
        location AS (
            SELECT content_hash,
                   count(DISTINCT repo_full_name) FILTER (
                       WHERE regexp_matches(path, '(^|/)(site-packages|node_modules)/')) AS vendored_repos
            FROM files GROUP BY content_hash
        ),
        common AS (
            SELECT content_hash, first(path ORDER BY n DESC, path) AS common_path
            FROM (SELECT content_hash, path, count(*) AS n FROM files GROUP BY ALL)
            GROUP BY content_hash
        ),
        source_check AS (
            SELECT c.content_hash, CASE
                WHEN c.source IS NULL THEN NULL
                WHEN c.source NOT IN (SELECT full_name FROM repos) THEN 'not_in_snapshot'
                WHEN EXISTS (SELECT 1 FROM pairs p WHERE p.repository_id = c.source
                             AND p.content_hash = c.content_hash) THEN 'exact_copy'
                WHEN EXISTS (SELECT 1 FROM pairs p JOIN names m USING (content_hash)
                             WHERE p.repository_id = c.source
                             AND m.name = (SELECT name FROM names WHERE content_hash = c.content_hash))
                     THEN 'same_name'
                ELSE 'not_found' END AS source_evidence
            FROM codes c
        ),
        coded_pairs AS (
            SELECT p.repository_id, c.content_hash, c.source
            FROM pairs p JOIN codes c USING (content_hash) WHERE c.source IS NOT NULL
        ),
        siblings AS (
            -- Share of a content's repositories that also hold another sampled content with its source.
            SELECT a.content_hash,
                   count(DISTINCT a.repository_id) FILTER (WHERE b.content_hash IS NOT NULL)
                       / count(DISTINCT a.repository_id) AS sibling_share
            FROM coded_pairs a
            LEFT JOIN coded_pairs b ON b.repository_id = a.repository_id
                AND b.source = a.source AND b.content_hash <> a.content_hash
            GROUP BY a.content_hash
        )
        SELECT s.rank, s.stratum, s.content_hash, a.name, s.repo_count, s.owner_count,
               round(sp.catalog_share, 3) AS catalog_share,
               CASE WHEN sp.catalog_share >= 0.5 THEN 'catalog' ELSE 'projects' END AS spread,
               round(l.vendored_repos / s.repo_count, 3) AS vendored_share,
               a.body_chars, a.has_scripts, a.has_references, cp.common_path,
               sp.most_starred_repo, sp.most_starred_repo_stars,
               c.category, c.source, sc.source_evidence,
               round(sb.sibling_share, 3) AS sibling_share, c.rationale,
               regexp_replace(a.description, '\\s+', ' ', 'g') AS description
        FROM sample s
        JOIN artifacts a ON a.file_sha = s.content_hash AND a.dedup_primary = 1
        JOIN spread sp USING (content_hash)
        JOIN location l USING (content_hash)
        JOIN common cp USING (content_hash)
        LEFT JOIN codes c USING (content_hash)
        LEFT JOIN source_check sc USING (content_hash)
        LEFT JOIN siblings sb USING (content_hash)
        ORDER BY s.rank
    ''')
    # Written before validation so a coder can see the evidence for uncoded rows.
    con.sql('SELECT * FROM classified').write_csv(str(output / 'qualitative_classification.csv'), header=True)
    problems = [row[0] for row in con.execute(f'''
        SELECT 'uncoded ' || content_hash FROM classified WHERE category IS NULL
        UNION ALL SELECT 'not in sample ' || content_hash FROM codes ANTI JOIN sample USING (content_hash)
        UNION ALL SELECT 'coded twice ' || content_hash FROM codes GROUP BY content_hash HAVING count(*) > 1
        UNION ALL SELECT 'unknown category ' || content_hash FROM codes WHERE category NOT IN {CATEGORIES}
        UNION ALL SELECT 'missing rationale ' || content_hash FROM codes WHERE rationale IS NULL
        UNION ALL SELECT 'name mismatch ' || c.content_hash FROM codes c JOIN names m USING (content_hash)
            WHERE c.name IS DISTINCT FROM m.name
    ''').fetchall()]
    if problems:
        raise SystemExit('Fix data/analysis/qualitative_codes.csv:\n' + '\n'.join(problems))

    summary = con.sql('''
        SELECT stratum, category, count(*) AS contents,
               sum(repo_count) AS repo_occurrences,
               round(sum(repo_count) / sum(sum(repo_count)) OVER (PARTITION BY stratum), 3)
                   AS share_of_stratum_occurrences,
               count(*) FILTER (WHERE spread = 'catalog') AS catalog_spread_contents
        FROM classified GROUP BY stratum, category ORDER BY stratum, contents DESC, category
    ''')
    summary.write_csv(str(output / 'qualitative_summary.csv'), header=True)
    summary.show()


if __name__ == '__main__':
    main()
