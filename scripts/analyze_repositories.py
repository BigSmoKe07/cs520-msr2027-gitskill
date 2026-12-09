"""RQ2 Member 3: repository-level characteristics and reuse (full data).

Run: .venv/bin/python scripts/analyze_repositories.py

A reused content appears in many repositories and the data cannot say which one
created it, so every repository feature is aggregated across all repositories
holding the content. Median is the primary aggregate; maximum is reported only
as a sensitivity check, because it rises mechanically with repository count.
See data/analysis/repository_analysis.md.
"""

import csv
import hashlib
import json
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
# Keep plotting caches inside the ignored project environment.
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.venv/repository-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

STAR_BINS = [(0, 1), (1, 10), (10, 100), (100, 1000), (1000, 10000), (10000, None)]
AGE_BINS = [(0, 180), (180, 365), (365, 730), (730, 1460), (1460, 2920), (2920, None)]
TOP_LANGUAGES = 10
SHUFFLE_SEED = 20261209
# repo_count is constant within single-repository contents, so Spearman is undefined there;
# multi_owner_only keeps the owner-based reuse definition from the project overview in view.
SCOPES = {
    'all_contents': 'true',
    'reused_only': 'repo_count >= 2',
    'multi_owner_only': 'owner_count >= 2',
    'excluding_above_p99_reuse': 'repo_count <= {p99}',
    'no_known_forks': 'fork_repo_count = 0',
}
GROUP_STATS = '''count(*) AS n_contents, avg(repo_count) AS mean_repo_count,
    median(repo_count) AS median_repo_count,
    quantile_cont(repo_count, .95) AS p95_repo_count,
    max(repo_count) AS max_repo_count,
    count(*) FILTER(WHERE repo_count >= 2) AS n_reused_contents,
    avg((repo_count >= 2)::INTEGER) AS reuse_prevalence'''
# Average-rank Spearman, matching Members 1 and 2.
SPEARMAN = '''WITH ranked AS (
        SELECT rank() OVER(ORDER BY {feature})
                   + (count(*) OVER(PARTITION BY {feature}) - 1) / 2.0 AS x,
               rank() OVER(ORDER BY repo_count)
                   + (count(*) OVER(PARTITION BY repo_count) - 1) / 2.0 AS y,
               rank() OVER(ORDER BY owner_count)
                   + (count(*) OVER(PARTITION BY owner_count) - 1) / 2.0 AS z
        FROM features WHERE {feature} IS NOT NULL AND ({predicate}))
    SELECT count(*) AS n_contents, corr(x, y) AS spearman_repo_count,
           corr(x, z) AS spearman_owner_count FROM ranked'''


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write_csv(path, rows):
    require(bool(rows), f'No rows for {path}')
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def bin_label(lo, hi, unit=''):
    return f'{lo:,}{unit}+' if hi is None else f'{lo:,}–<{hi:,}{unit}'


def prevalence_chart(path, groups, xlabel, title, note):
    fig, ax = plt.subplots(figsize=(11, 6))
    heights = [g['reuse_prevalence'] * 100 for g in groups]
    ax.bar(range(len(groups)), heights, color='#3974a5')
    ax.set_xticks(range(len(groups)), [f"{g['bin']}\nn={g['n_contents']:,}" for g in groups], fontsize=9)
    ax.set_ylabel('Contents appearing in 2+ repositories (%)')
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.grid(axis='y', alpha=.2)
    ax.set_axisbelow(True)
    for i, height in enumerate(heights):
        ax.annotate(f'{height:.1f}%', (i, height), xytext=(0, 4),
                    textcoords='offset points', ha='center', fontsize=9)
    ax.set_ylim(0, max(heights) * 1.18)
    fig.text(.5, .015, note, ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    out = ROOT / 'data/analysis'
    processed = ROOT / 'data/processed'
    out.mkdir(parents=True, exist_ok=True)
    pairs_path = processed / 'rq1_skill_repository_owners.parquet'
    reuse_path = out / 'reuse_by_content.csv'
    manifest_path = ROOT / 'data/download_manifest.json'
    for path in [pairs_path, reuse_path, manifest_path]:
        require(path.exists(), f'Missing required input: {path.relative_to(ROOT)}. '
                               'See data/README.md to rebuild it.')

    manifest = json.loads(manifest_path.read_text())
    repo_files = [f for f in manifest['files'] if f['path'].startswith('data/repos/')]
    require(len(repo_files) == 1, 'Unexpected repository manifest.')
    print('Verifying repository source size and SHA-256...', flush=True)
    for entry in repo_files:
        path = ROOT / 'data/raw' / Path(entry['path']).relative_to('data')
        require(path.stat().st_size == entry['size'] and file_hash(path) == entry['sha256'],
                f'Invalid source: {path}')
    # Q1 outputs are inputs here; prove the run leaves them untouched.
    protected = {str(p.relative_to(ROOT)): file_hash(p) for p in [pairs_path, reuse_path]}

    c = duckdb.connect()
    c.execute(f"SET temp_directory='{ROOT}/data/raw/.repository_duckdb_tmp'")

    def rows(sql):
        result = c.execute(sql)
        columns = [x[0] for x in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]

    def scalar(sql):
        return c.execute(sql).fetchall()[0][0]

    c.read_parquet(str(pairs_path)).create_view('pairs')
    c.read_csv(str(reuse_path)).create_view('reuse')
    c.execute(f'''CREATE TEMP TABLE repos AS SELECT full_name, owner, stars, is_fork,
        language, try_cast(created_at AS TIMESTAMP) AS created_at,
        try_cast(pushed_at AS TIMESTAMP) AS pushed_at, metadata_fetched
        FROM read_parquet('{ROOT}/data/raw/repos/*.parquet')''')

    n_repos = scalar('SELECT count(*) FROM repos')
    require(n_repos == scalar('SELECT count(DISTINCT full_name) FROM repos'),
            'Duplicate repository names.')
    require(scalar('SELECT count(*) FROM repos WHERE full_name IS NULL OR owner IS NULL') == 0,
            'Missing repository identifiers.')
    require(scalar('SELECT count(*) FROM repos WHERE stars < 0 OR is_fork NOT IN (0, 1)') == 0,
            'Invalid repository metadata values.')
    # created_at is stored as text upstream; count every value that will not parse.
    unparsed_created = scalar(f'''SELECT count(*) FROM read_parquet('{ROOT}/data/raw/repos/*.parquet')
        WHERE created_at IS NOT NULL AND try_cast(created_at AS TIMESTAMP) IS NULL''')
    unparsed_pushed = scalar(f'''SELECT count(*) FROM read_parquet('{ROOT}/data/raw/repos/*.parquet')
        WHERE pushed_at IS NOT NULL AND try_cast(pushed_at AS TIMESTAMP) IS NULL''')
    require(unparsed_created == 0 and unparsed_pushed == 0,
            f'Unparsable timestamps: {unparsed_created} created_at, {unparsed_pushed} pushed_at.')
    # metadata_fetched is 1 for every row, so empty metadata shows up as NULL stars instead.
    empty_metadata = scalar('SELECT count(*) FROM repos WHERE stars IS NULL')
    require(scalar('''SELECT count(*) FROM repos WHERE (stars IS NULL) <> (created_at IS NULL)
        OR (stars IS NULL) <> (is_fork IS NULL) OR (stars IS NULL) <> (language IS NULL)''') == 0,
            'Repository metadata is only partly missing; revisit the coverage rule.')

    # One fixed reference date from the data, so repository age never depends on the run date.
    reference_date = scalar('SELECT max(pushed_at) FROM repos')
    require(reference_date is not None, 'No parsable pushed_at values.')
    require(scalar(f"SELECT count(*) FROM repos WHERE created_at > TIMESTAMP '{reference_date}'") == 0,
            'A repository was created after the reference date.')
    c.execute(f'''CREATE TEMP TABLE repo_features AS SELECT full_name, owner, stars, is_fork,
        CASE WHEN language IS NULL THEN NULL WHEN language = '' THEN 'none' ELSE language END AS language,
        date_diff('day', created_at, TIMESTAMP '{reference_date}') AS repo_age_days
        FROM repos''')
    require(scalar('SELECT count(*) FROM repo_features WHERE repo_age_days < 0') == 0,
            'Negative repository age.')

    c.execute('''CREATE TEMP TABLE content_repos AS SELECT p.content_hash, p.owner_id,
        r.full_name, r.stars, r.is_fork, r.language, r.repo_age_days
        FROM pairs p JOIN repo_features r ON p.repository_id = r.full_name''')
    n_pairs = scalar('SELECT count(*) FROM pairs')
    require(scalar('SELECT count(*) FROM content_repos') == n_pairs, 'Repository join changed row count.')
    require(scalar('SELECT count(*) FROM pairs ANTI JOIN repo_features ON repository_id = full_name') == 0,
            'A content occurrence has no repository metadata row.')
    require(scalar('SELECT count(*) FROM (SELECT content_hash, full_name FROM content_repos GROUP BY ALL HAVING count(*) > 1)') == 0,
            'Duplicate content-repository rows; the Q1 table should already be distinct.')

    # Null model: permute stars across all content-repository rows with a fixed order, so
    # repository counts and the star distribution are unchanged but the link to the content
    # is destroyed. Aggregating a heavy-tailed variable over N rows depends on N by itself;
    # this says how much of the observed star association that alone can produce.
    c.execute('''CREATE TEMP TABLE numbered AS SELECT content_hash, stars, repo_age_days, language,
        row_number() OVER(ORDER BY content_hash, full_name) AS rn FROM content_repos''')
    # Each feature is permuted independently, so no null inherits another's structure.
    c.execute(f'''CREATE TEMP TABLE permuted AS SELECT
        stars AS shuffled_stars, repo_age_days AS shuffled_repo_age_days,
        language AS shuffled_language,
        row_number() OVER(ORDER BY hash(rn * 1000003 + {SHUFFLE_SEED}), rn) AS rn,
        row_number() OVER(ORDER BY hash(rn * 7368787 + {SHUFFLE_SEED}), rn) AS age_rn,
        row_number() OVER(ORDER BY hash(rn * 2654435761 + {SHUFFLE_SEED}), rn) AS language_rn
        FROM numbered''')
    language_multiset = '''SELECT list_sort(list(language || ':' || n)) FROM (
        SELECT {column} AS language, count(*) AS n FROM {table}
        WHERE {column} IS NOT NULL GROUP BY {column})'''
    require(scalar('SELECT count(*) FROM permuted') == scalar('SELECT count(*) FROM numbered')
            and scalar('SELECT sum(shuffled_stars) FROM permuted') == scalar('SELECT sum(stars) FROM numbered')
            and scalar('SELECT sum(shuffled_repo_age_days) FROM permuted') == scalar('SELECT sum(repo_age_days) FROM numbered')
            and scalar(language_multiset.format(column='shuffled_language', table='permuted'))
                == scalar(language_multiset.format(column='language', table='numbered')),
            'A permutation changed the data.')
    c.execute('''CREATE TEMP TABLE shuffled_rows AS
        SELECT n.content_hash, s.shuffled_stars, a.shuffled_repo_age_days, l.shuffled_language
        FROM numbered n JOIN permuted s ON n.rn = s.rn
        JOIN permuted a ON n.rn = a.age_rn
        JOIN permuted l ON n.rn = l.language_rn''')
    c.execute('''CREATE TEMP TABLE shuffled AS SELECT content_hash,
        median(shuffled_stars) AS shuffled_median_stars,
        median(shuffled_repo_age_days) AS shuffled_median_repo_age_days
        FROM shuffled_rows GROUP BY content_hash''')
    # The mode is taken the same way as the real one, so only the link to the content differs.
    c.execute('''CREATE TEMP TABLE modal_shuffled AS
        SELECT content_hash, shuffled_language AS shuffled_modal_language FROM (
            SELECT content_hash, shuffled_language, count(*) AS n_repos,
                row_number() OVER(PARTITION BY content_hash
                    ORDER BY count(*) DESC, shuffled_language ASC) AS rk
            FROM shuffled_rows WHERE shuffled_language IS NOT NULL
            GROUP BY content_hash, shuffled_language)
        WHERE rk = 1''')

    # Modal language: most repositories, alphabetical tie-break, so reruns agree.
    c.execute('''CREATE TEMP TABLE modal AS SELECT content_hash, language AS modal_language,
        n_repos AS modal_language_repos FROM (
            SELECT content_hash, language, count(*) AS n_repos,
                row_number() OVER(PARTITION BY content_hash
                    ORDER BY count(*) DESC, language ASC) AS rk
            FROM content_repos WHERE language IS NOT NULL GROUP BY content_hash, language)
        WHERE rk = 1''')
    c.execute('''CREATE TEMP TABLE aggregated AS SELECT content_hash,
        count(DISTINCT full_name) AS repo_count,
        count(DISTINCT owner_id) AS owner_count,
        count(*) FILTER(WHERE stars IS NOT NULL) AS repos_with_metadata,
        count(*) FILTER(WHERE is_fork = 0) AS nonfork_repo_count,
        count(*) FILTER(WHERE is_fork = 1) AS fork_repo_count,
        count(*) FILTER(WHERE language IS NOT NULL) AS repos_with_language,
        median(stars) AS median_stars, max(stars) AS max_stars, min(stars) AS min_stars,
        median(repo_age_days) AS median_repo_age_days, max(repo_age_days) AS max_repo_age_days
        FROM content_repos GROUP BY content_hash''')
    c.execute('''CREATE TEMP TABLE features AS SELECT a.*, m.modal_language, m.modal_language_repos,
        n.shuffled_median_stars, n.shuffled_median_repo_age_days, z.shuffled_modal_language
        FROM aggregated a LEFT JOIN modal m USING(content_hash)
        JOIN shuffled n USING(content_hash)
        LEFT JOIN modal_shuffled z USING(content_hash)''')

    n = scalar('SELECT count(*) FROM reuse')
    require(scalar('SELECT count(*) FROM features') == n
            == scalar('SELECT count(DISTINCT content_hash) FROM features'), 'Join multiplied records.')
    for left, right in [('reuse', 'features'), ('features', 'reuse')]:
        require(scalar(f'SELECT count(*) FROM {left} ANTI JOIN {right} USING(content_hash)') == 0,
                'Content coverage mismatch with Q1.')
    # Reuse counts must reproduce Q1 exactly, or the aggregates describe a different sample.
    require(scalar('''SELECT count(*) FROM features f JOIN reuse u USING(content_hash)
        WHERE f.repo_count <> u.repo_count OR f.owner_count <> u.owner_count''') == 0,
            'Recomputed reuse counts disagree with Q1.')
    require(scalar('''SELECT count(*) FROM features WHERE repo_count < 1
        OR owner_count > repo_count OR nonfork_repo_count + fork_repo_count > repo_count
        OR nonfork_repo_count + fork_repo_count <> repos_with_metadata
        OR repos_with_metadata > repo_count OR repos_with_language > repo_count
        OR max_stars < median_stars OR min_stars > median_stars
        OR max_repo_age_days < median_repo_age_days
        OR (modal_language IS NULL) <> (repos_with_language = 0)
        OR modal_language_repos > repos_with_language''') == 0, 'Inconsistent aggregates.')

    target = processed / 'rq2_repository_features.parquet'
    c.sql('SELECT * FROM features ORDER BY content_hash').write_parquet(str(target), compression='zstd')
    c.read_parquet(str(target)).create_view('saved')
    require(scalar('''SELECT count(*) FROM ((SELECT * FROM features EXCEPT SELECT * FROM saved)
        UNION ALL (SELECT * FROM saved EXCEPT SELECT * FROM features))''') == 0,
            'Parquet round-trip mismatch.')
    c.sql('SELECT * FROM saved ORDER BY content_hash LIMIT 20').write_csv(
        str(out / 'repository_features_preview.csv'), header=True)

    p99 = scalar('SELECT quantile_cont(repo_count, .99) FROM features')
    correlations = []
    for feature in ['median_stars', 'shuffled_median_stars', 'max_stars',
                    'median_repo_age_days', 'shuffled_median_repo_age_days', 'max_repo_age_days']:
        for scope, predicate in SCOPES.items():
            stats = rows(SPEARMAN.format(feature=feature, predicate=predicate.format(p99=p99)))[0]
            require(stats['n_contents'] > 1 and stats['spearman_repo_count'] == stats['spearman_repo_count'],
                    f'Undefined Spearman for {feature} in scope {scope}.')
            correlations.append(dict(feature=feature, scope=scope, **stats))
    write_csv(out / 'repository_correlations.csv', correlations)

    groups = []
    charts = [
        ('median_stars', STAR_BINS, '', 'Median stars across repositories containing the content',
         'Repository popularity and reuse', 'repository_stars_reuse.png'),
        ('median_repo_age_days', AGE_BINS, 'd', 'Median repository age in days at the reference date',
         'Repository age and reuse', 'repository_age_reuse.png')]
    note = ('One observation per unique content; exact-file reuse. Features are medians across all '
            'repositories holding the content. Group boundaries are fixed, not quantiles.')
    for feature, bins, unit, xlabel, title, filename in charts:
        current = []
        for lo, hi in bins:
            predicate = f'{feature} >= {lo}' + (f' AND {feature} < {hi}' if hi is not None else '')
            stats = rows(f'SELECT {GROUP_STATS} FROM features WHERE {feature} IS NOT NULL AND {predicate}')[0]
            record = dict(feature=feature, bin=bin_label(lo, hi, unit),
                          lower_inclusive=lo, upper_exclusive=hi, **stats)
            groups.append(record)
            current.append(record)
        require(sum(g['n_contents'] for g in current)
                == scalar(f'SELECT count(*) FROM features WHERE {feature} IS NOT NULL'),
                f'Bins do not cover every {feature} value.')
        prevalence_chart(out / filename, current, xlabel, title, note)
    write_csv(out / 'repository_groups.csv', groups)

    # The mode is level between two languages for a large share of reused contents, and
    # the alphabetical tie-break then decides it. Report that rate, and the untied subset,
    # beside every language: without them the comparison measures the tie-break.
    c.execute('''CREATE TEMP TABLE language_ties AS
        WITH counted AS (
            SELECT content_hash, language, count(*) AS n
            FROM content_repos WHERE language IS NOT NULL GROUP BY 1, 2),
        marked AS (
            SELECT content_hash, n, max(n) OVER(PARTITION BY content_hash) AS top_n
            FROM counted)
        SELECT content_hash, count(*) FILTER(WHERE n = top_n) > 1 AS modal_language_tied
        FROM marked GROUP BY content_hash''')
    tied, tied_reused, reused_with_language = rows('''SELECT
        count(*) FILTER(WHERE t.modal_language_tied) AS tied,
        count(*) FILTER(WHERE t.modal_language_tied AND f.repo_count >= 2) AS tied_reused,
        count(*) FILTER(WHERE f.repo_count >= 2) AS reused
        FROM features f JOIN language_ties t USING(content_hash)''')[0].values()
    tied_share = tied_reused / reused_with_language
    # The null is tied even more often, so it cannot correct the bias it shares.
    null_tied_share = rows('''WITH counted AS (
            SELECT content_hash, shuffled_language, count(*) AS n
            FROM shuffled_rows WHERE shuffled_language IS NOT NULL GROUP BY 1, 2),
        marked AS (
            SELECT content_hash, n, max(n) OVER(PARTITION BY content_hash) AS top_n FROM counted),
        tops AS (
            SELECT content_hash, count(*) FILTER(WHERE n = top_n) > 1 AS tied
            FROM marked GROUP BY content_hash)
        SELECT avg((t.tied)::INTEGER) FILTER(WHERE f.repo_count >= 2) AS null_tied_share
        FROM tops t JOIN features f USING(content_hash)''')[0]['null_tied_share']
    # The null takes the mode the same way, so it inherits the same tie-break.
    languages = rows(f'''WITH observed AS (
            SELECT modal_language AS language, {GROUP_STATS}
            FROM features WHERE modal_language IS NOT NULL GROUP BY modal_language),
        untied AS (
            SELECT f.modal_language AS language, count(*) AS untied_contents,
                avg((f.repo_count >= 2)::INTEGER) AS untied_reuse_prevalence
            FROM features f JOIN language_ties t USING(content_hash)
            WHERE f.modal_language IS NOT NULL AND NOT t.modal_language_tied
            GROUP BY f.modal_language),
        null_model AS (
            SELECT shuffled_modal_language AS language, count(*) AS null_n_contents,
                avg((repo_count >= 2)::INTEGER) AS null_reuse_prevalence
            FROM features WHERE shuffled_modal_language IS NOT NULL GROUP BY shuffled_modal_language)
        SELECT * FROM observed FULL OUTER JOIN untied USING(language)
        FULL OUTER JOIN null_model USING(language)
        ORDER BY n_contents DESC NULLS LAST, language''')
    write_csv(out / 'repository_languages.csv', languages)
    require(sum(g['n_contents'] or 0 for g in languages)
            == scalar('SELECT count(*) FROM features WHERE modal_language IS NOT NULL')
            and sum(g['null_n_contents'] or 0 for g in languages)
            == scalar('SELECT count(*) FROM features WHERE shuffled_modal_language IS NOT NULL'),
            'Language groups do not cover every content.')
    named = [g for g in languages if g['n_contents']]
    top = sorted(named[:TOP_LANGUAGES], key=lambda g: g['reuse_prevalence'], reverse=True)
    spread = lambda column: max(g[column] or 0 for g in top) - min(g[column] or 0 for g in top)
    fig, ax = plt.subplots(figsize=(11, 6.6))
    positions = list(range(len(top)))[::-1]
    heights = [g['reuse_prevalence'] * 100 for g in top]
    nulls = [(g['untied_reuse_prevalence'] or 0) * 100 for g in top]
    ax.barh([i + .2 for i in positions], heights, height=.4, color='#3974a5',
            label='all contents, mode decided alphabetically when level')
    ax.barh([i - .2 for i in positions], nulls, height=.4, color='#b9b9b9',
            label='contents with one strictly most common language')
    ax.set_yticks(positions, [f"{g['language']} (n={g['n_contents']:,})" for g in top], fontsize=9)
    ax.set_xlabel('Contents appearing in 2+ repositories (%)')
    ax.set_title(f'Reuse by modal repository language (top {len(top)} by content count)')
    ax.grid(axis='x', alpha=.2)
    ax.set_axisbelow(True)
    ax.legend(loc='lower right', fontsize=8, framealpha=.9)
    for i, height, null in zip(positions, heights, nulls):
        ax.annotate(f'{height:.1f}%', (height, i + .2), xytext=(4, 0),
                    textcoords='offset points', va='center', fontsize=9)
        ax.annotate(f'{null:.1f}%', (null, i - .2), xytext=(4, 0),
                    textcoords='offset points', va='center', fontsize=8, color='#555555')
    ax.set_xlim(0, max(heights + nulls) * 1.14)
    fig.text(.5, .02, '\n'.join([
        "'none' means GitHub detected no primary language. One observation per unique content.",
        'The modal language is the most common one across a content\'s repositories, and is decided',
        f'alphabetically when two are level, as it is for {tied_reused:,} reused contents ({tied_share:.1%}).',
        'These bars are a diagnostic of that bias, not a finding about languages.']),
             ha='center', va='bottom', fontsize=8, linespacing=1.5)
    fig.tight_layout(rect=(0, .145, 1, 1))
    fig.savefig(out / 'repository_language_reuse.png', dpi=180)
    plt.close(fig)

    summary = dict(data_scope='full', repositories=n_repos, content_repository_pairs=n_pairs,
        unique_contents=n, reference_date=str(reference_date),
        repositories_without_metadata=empty_metadata,
        fork_repositories=scalar('SELECT count(*) FROM repo_features WHERE is_fork = 1'),
        contents_missing_all_metadata=scalar('SELECT count(*) FROM features WHERE repos_with_metadata = 0'),
        contents_missing_language=scalar('SELECT count(*) FROM features WHERE modal_language IS NULL'),
        contents_with_incomplete_metadata=scalar('SELECT count(*) FROM features WHERE repos_with_metadata < repo_count'),
        contents_touching_a_fork=scalar('SELECT count(*) FROM features WHERE fork_repo_count > 0'),
        contents_with_no_detected_language=scalar("SELECT count(*) FROM features WHERE modal_language = 'none'"),
        distinct_modal_languages=len(named),
        modal_language_tied_contents=tied,
        modal_language_tied_reused_contents=tied_reused,
        modal_language_tied_share_of_reused=tied_share,
        modal_language_null_tied_share_of_reused=null_tied_share,
        top_language_prevalence_spread=spread('reuse_prevalence'),
        top_language_untied_prevalence_spread=spread('untied_reuse_prevalence'),
        top_language_null_prevalence_spread=spread('null_reuse_prevalence'),
        modal_language_usable=False,
        median_stars_spearman_repo_count=correlations[0]['spearman_repo_count'],
        median_stars_spearman_reused_only=next(r['spearman_repo_count'] for r in correlations
            if r['feature'] == 'median_stars' and r['scope'] == 'reused_only'),
        shuffled_median_stars_spearman_reused_only=next(r['spearman_repo_count'] for r in correlations
            if r['feature'] == 'shuffled_median_stars' and r['scope'] == 'reused_only'),
        median_age_spearman_reused_only=next(r['spearman_repo_count'] for r in correlations
            if r['feature'] == 'median_repo_age_days' and r['scope'] == 'reused_only'),
        shuffled_median_age_spearman_reused_only=next(r['spearman_repo_count'] for r in correlations
            if r['feature'] == 'shuffled_median_repo_age_days' and r['scope'] == 'reused_only'),
        max_stars_spearman_repo_count=next(r['spearman_repo_count'] for r in correlations
                                           if r['feature'] == 'max_stars' and r['scope'] == 'all_contents'),
        median_age_spearman_repo_count=next(r['spearman_repo_count'] for r in correlations
                                            if r['feature'] == 'median_repo_age_days' and r['scope'] == 'all_contents'),
        p99_repo_count=p99, feature_table=str(target.relative_to(ROOT)), validation_status='passed')
    (out / 'repository_summary.json').write_text(json.dumps(summary, indent=2) + '\n')

    preserved = {name: file_hash(ROOT / name) for name in protected}
    require(preserved == protected, 'A Q1 input changed during this run.')
    audit = dict(status='passed', source_manifest=str(manifest_path.relative_to(ROOT)),
        manifest_sha256=file_hash(manifest_path), verified_repository_bytes=sum(f['size'] for f in repo_files),
        preserved_q1_input_sha256=preserved, reference_date=str(reference_date),
        reference_date_source='max parsable pushed_at across all repositories',
        unparsable_created_at=unparsed_created, unparsable_pushed_at=unparsed_pushed,
        repository_name_uniqueness='passed', bidirectional_content_coverage='passed',
        reuse_counts_match_q1='passed', join_cardinality='passed',
        output_parquet_roundtrip='passed', bin_coverage='passed',
        aggregation='median primary, maximum as sensitivity only; modal language with alphabetical tie-break',
        permutation_nulls=dict(seed=SHUFFLE_SEED, features=['stars', 'repo_age_days', 'language'],
            preserves='repository counts and each feature distribution',
            destroys="the link between a content and its own repositories' values",
            independent_permutations=True),
        output_features_sha256=file_hash(target), summary=summary, correlations=correlations,
        star_distribution=rows('''SELECT count(*) AS n_contents, median(median_stars) AS median_of_medians,
            quantile_cont(median_stars, .9) AS p90, quantile_cont(median_stars, .99) AS p99,
            max(median_stars) AS max FROM features'''),
        metadata_coverage=rows('''SELECT repos_with_metadata = repo_count AS complete_metadata,
            count(*) AS n_contents FROM features GROUP BY ALL ORDER BY complete_metadata'''),
        fork_coverage=rows('''SELECT fork_repo_count > 0 AS touches_a_fork,
            repos_with_metadata < repo_count AS fork_status_partly_unknown,
            count(*) AS n_contents FROM features GROUP BY ALL
            ORDER BY touches_a_fork, fork_status_partly_unknown'''),
        languages=languages, groups=groups)
    (out / 'repository_audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)
    print(json.dumps(correlations[:8], indent=2), flush=True)


if __name__ == '__main__':
    main()
