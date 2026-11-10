"""Inspect local source schemas and validate the proposed RQ1 join."""

import json
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]


def main():
    con = duckdb.connect()
    schemas = {}
    for table in ('artifacts', 'repos'):
        pattern = str(ROOT / 'data/raw' / table / '*.parquet')
        con.read_parquet(pattern, union_by_name=True).create_view(table)
        schemas[table] = [
            {'column': row[0], 'type': row[1]}
            for row in con.execute(f'DESCRIBE {table}').fetchall()
        ]

    # Materialize only identifiers to avoid repeatedly scanning full source tables.
    con.execute('CREATE TEMP TABLE skill_keys AS SELECT file_sha, repo_full_name, path FROM artifacts')
    con.execute('CREATE TEMP TABLE repo_keys AS SELECT full_name, owner FROM repos')

    queries = {
        'artifact_rows': 'SELECT count(*) FROM skill_keys',
        'repository_rows': 'SELECT count(*) FROM repo_keys',
        'distinct_contents': 'SELECT count(DISTINCT file_sha) FROM skill_keys',
        'distinct_artifact_repositories': 'SELECT count(DISTINCT repo_full_name) FROM skill_keys',
        'distinct_owners': 'SELECT count(DISTINCT owner) FROM repo_keys',
        'missing_content_hashes': "SELECT count(*) FROM skill_keys WHERE file_sha IS NULL OR trim(file_sha) = ''",
        'malformed_content_hashes': "SELECT count(*) FROM skill_keys WHERE file_sha IS NOT NULL AND NOT regexp_full_match(file_sha, '[0-9a-f]{40}')",
        'missing_artifact_repositories': "SELECT count(*) FROM skill_keys WHERE repo_full_name IS NULL OR trim(repo_full_name) = ''",
        'missing_artifact_paths': "SELECT count(*) FROM skill_keys WHERE path IS NULL OR trim(path) = ''",
        'missing_repository_names': "SELECT count(*) FROM repo_keys WHERE full_name IS NULL OR trim(full_name) = ''",
        'missing_repository_owners': "SELECT count(*) FROM repo_keys WHERE owner IS NULL OR trim(owner) = ''",
        'duplicate_repository_name_rows': 'SELECT coalesce(sum(n - 1), 0) FROM (SELECT count(*) n FROM repo_keys GROUP BY full_name HAVING count(*) > 1)',
        'duplicate_repository_path_rows': 'SELECT coalesce(sum(n - 1), 0) FROM (SELECT count(*) n FROM skill_keys GROUP BY repo_full_name, path HAVING count(*) > 1)',
        'distinct_content_repository_pairs': 'SELECT count(*) FROM (SELECT DISTINCT file_sha, repo_full_name FROM skill_keys)',
        'unmatched_artifact_rows': 'SELECT count(*) FROM skill_keys a ANTI JOIN repo_keys r ON a.repo_full_name = r.full_name',
        'joined_rows': 'SELECT count(*) FROM skill_keys a LEFT JOIN repo_keys r ON a.repo_full_name = r.full_name',
        'joined_rows_missing_owner': "SELECT count(*) FROM skill_keys a LEFT JOIN repo_keys r ON a.repo_full_name = r.full_name WHERE r.owner IS NULL OR trim(r.owner) = ''",
    }
    metrics = {}
    for name, query in queries.items():
        metrics[name] = con.execute(query).fetchone()[0]
        print(f'{name}: {metrics[name]}', flush=True)
    metrics['extra_occurrences_within_content_repository_pairs'] = (
        metrics['artifact_rows'] - metrics['distinct_content_repository_pairs']
    )

    report = {'schemas': schemas, 'metrics': metrics}
    output = ROOT / 'data/schema_report.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(f'Report: {output.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
