"""Build and validate one row per distinct skill content and repository."""

import json
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]


def main():
    output_dir = ROOT / 'data/processed'
    output_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for table in ('artifacts', 'repos'):
        con.read_parquet(str(ROOT / 'data/raw' / table / '*.parquet')).create_view(table)

    duplicate_repository_keys = con.execute('''
        SELECT count(*) FROM (
            SELECT full_name FROM repos GROUP BY full_name HAVING count(*) > 1
        )
    ''').fetchall()[0][0]
    if duplicate_repository_keys:
        raise ValueError('Repository metadata contains duplicate join keys.')
    unmatched = con.execute('''
        SELECT count(*) FROM artifacts a
        ANTI JOIN repos r ON a.repo_full_name = r.full_name
    ''').fetchall()[0][0]
    if unmatched:
        raise ValueError(f'{unmatched} occurrences have no matching repository metadata.')

    # A left join exposes missing metadata rather than silently dropping skills.
    con.execute('''
        CREATE TEMP TABLE occurrences AS
        SELECT a.file_sha AS content_hash,
               a.repo_full_name AS repository_id,
               r.owner AS owner_id
        FROM artifacts a LEFT JOIN repos r ON a.repo_full_name = r.full_name
    ''')
    source_rows = con.execute('SELECT count(*) FROM artifacts').fetchall()[0][0]
    joined_rows = con.execute('SELECT count(*) FROM occurrences').fetchall()[0][0]
    if joined_rows != source_rows:
        raise ValueError('Join changed the occurrence count; check repository keys.')
    invalid = con.execute('''
        SELECT count(*) FROM occurrences
        WHERE content_hash IS NULL OR trim(content_hash) = ''
           OR repository_id IS NULL OR trim(repository_id) = ''
           OR owner_id IS NULL OR trim(owner_id) = ''
           OR NOT regexp_full_match(content_hash, '[0-9a-f]{40}')
    ''').fetchall()[0][0]
    if invalid:
        raise ValueError(f'{invalid} occurrences have missing or invalid identifiers.')

    con.execute('CREATE TEMP TABLE reuse AS SELECT DISTINCT * FROM occurrences')
    output = output_dir / 'rq1_skill_repository_owners.parquet'
    con.sql('SELECT * FROM reuse ORDER BY content_hash, repository_id').write_parquet(
        str(output), compression='zstd'
    )
    con.read_parquet(str(output)).create_view('saved')
    duplicate_pairs = con.execute('''
        SELECT count(*) FROM (
            SELECT content_hash, repository_id FROM saved
            GROUP BY content_hash, repository_id HAVING count(*) > 1
        )
    ''').fetchall()[0][0]
    missing = con.execute('''
        SELECT count(*) FROM (SELECT * FROM occurrences EXCEPT SELECT * FROM saved)
    ''').fetchall()[0][0]
    extra = con.execute('''
        SELECT count(*) FROM (SELECT * FROM saved EXCEPT SELECT * FROM occurrences)
    ''').fetchall()[0][0]
    if duplicate_pairs or missing or extra:
        raise ValueError('Saved table failed uniqueness or source coverage checks.')

    row = con.execute('''
        SELECT count(*), count(DISTINCT content_hash),
               count(DISTINCT repository_id), count(DISTINCT owner_id)
        FROM saved
    ''').fetchall()[0]
    cross_repository_contents = con.execute('''
        SELECT count(*) FROM (
            SELECT content_hash FROM saved
            GROUP BY content_hash HAVING count(DISTINCT repository_id) > 1
        )
    ''').fetchall()[0][0]
    report = {
        'output': str(output.relative_to(ROOT)),
        'columns': ['content_hash', 'repository_id', 'owner_id'],
        'source_occurrences': source_rows,
        'joined_occurrences': joined_rows,
        'duplicate_repository_join_keys': duplicate_repository_keys,
        'unmatched_source_occurrences': unmatched,
        'output_rows': row[0],
        'distinct_contents': row[1],
        'distinct_repositories': row[2],
        'distinct_owners': row[3],
        'contents_preserved_in_multiple_repositories': cross_repository_contents,
        'collapsed_within_repository_occurrences': source_rows - row[0],
        'invalid_identifier_rows': invalid,
        'duplicate_content_repository_pairs': duplicate_pairs,
        'missing_source_combinations': missing,
        'unexpected_output_combinations': extra,
    }
    (output_dir / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    con.sql('SELECT * FROM saved ORDER BY content_hash, repository_id LIMIT 20').write_csv(
        str(output_dir / 'preview.csv'), header=True
    )
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
