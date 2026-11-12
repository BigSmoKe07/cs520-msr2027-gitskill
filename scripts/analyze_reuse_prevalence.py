"""Run: .venv/bin/python scripts/analyze_reuse_prevalence.py

Input is the untouched Task 1 table. All contents, including singletons, are
included. Counts measure exact-file presence, not authorship or modified copies.
Owner counts use known owners only. Quantiles use continuous interpolation.
See data/README.md for provenance, reproduction, and output definitions.
"""

import csv
import json
import math
import os
from pathlib import Path
import tempfile

import duckdb

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'gitskills-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    # Task 1's current name first, so a stale pre-rename file is never preferred.
    candidates = [ROOT / 'data/processed/rq1_skill_repository_owners.parquet',
                  ROOT / 'data/processed/skill_repositories.parquet',
                  ROOT / 'data/cleaned/skill_repositories.csv']
    source = next((p for p in candidates if p.exists()), None)
    require(source is not None, 'No cleaned input available; run Task 1 separately.')
    con = duckdb.connect()
    relation = (con.read_parquet(str(source)) if source.suffix == '.parquet'
                else con.read_csv(str(source), all_varchar=True))
    relation.create_view('source')
    require({'content_hash', 'repository_id'} <= set(relation.columns), 'Missing required columns.')
    owners = 'owner_id' in relation.columns
    scalar = lambda sql: con.execute(sql).fetchone()[0]
    metrics = {'input_path': str(source.relative_to(ROOT)), 'data_scope': 'unknown',
               'owner_information_available': owners, 'n_rows': scalar('SELECT count(*) FROM source')}
    require(metrics['n_rows'] > 0, 'Empty input.')
    metrics['invalid_required_identifier_rows'] = scalar("""SELECT count(*) FROM source
        WHERE content_hash IS NULL OR trim(content_hash) = ''
        OR repository_id IS NULL OR trim(repository_id) = ''""")
    require(metrics['invalid_required_identifier_rows'] == 0, 'Missing required identifiers.')
    metrics['exact_duplicate_input_rows'] = metrics['n_rows'] - scalar('SELECT count(*) FROM (SELECT DISTINCT * FROM source)')
    pairs = scalar('SELECT count(*) FROM (SELECT DISTINCT content_hash, repository_id FROM source)')
    metrics['distinct_content_repository_pairs'] = pairs
    metrics['duplicate_content_repository_pair_rows'] = metrics['n_rows'] - pairs
    owner_expr = "nullif(trim(owner_id), '')" if owners else 'NULL::VARCHAR'
    con.execute(f'CREATE TEMP TABLE input AS SELECT content_hash, repository_id, {owner_expr} AS known_owner FROM source')
    if owners:
        conflicts = scalar('''SELECT count(*) FROM (SELECT repository_id FROM input
            GROUP BY repository_id HAVING count(DISTINCT known_owner) > 1)''')
        metrics['conflicting_repository_owner_mappings'] = conflicts
        require(conflicts == 0, 'Conflicting repository owners.')
    con.execute('''CREATE TEMP TABLE counts AS SELECT content_hash,
        count(DISTINCT repository_id) AS repo_count,
        count(DISTINCT known_owner) AS owner_count,
        bool_or(known_owner IS NULL) AS missing_owner
        FROM input GROUP BY content_hash''')
    names = ['n_unique_contents', 'n_reused_contents', 'reuse_prevalence', 'singleton_ratio',
             'mean_repo_count', 'median_repo_count', 'p95_repo_count', 'p99_repo_count', 'max_repo_count']
    values = con.execute('''SELECT count(*), count(*) FILTER (WHERE repo_count >= 2),
        avg((repo_count >= 2)::INTEGER), avg((repo_count = 1)::INTEGER),
        avg(repo_count), quantile_cont(repo_count, .5), quantile_cont(repo_count, .95),
        quantile_cont(repo_count, .99), max(repo_count) FROM counts''').fetchone()
    metrics.update(zip(names, values))
    n = metrics['n_unique_contents']
    require(n == scalar('SELECT count(DISTINCT content_hash) FROM input'), 'Content coverage mismatch.')
    require(scalar('SELECT min(repo_count) FROM counts') >= 1, 'Invalid repository count.')
    require(scalar('SELECT sum(repo_count) FROM counts') == pairs, 'Pair count mismatch.')
    require(math.isclose(metrics['reuse_prevalence'] + metrics['singleton_ratio'], 1, abs_tol=1e-12), 'Prevalence mismatch.')
    if owners:
        require(scalar('SELECT count(*) FROM counts WHERE owner_count < 0 OR owner_count > repo_count') == 0, 'Invalid owner counts.')
        metrics.update(zip(['n_multi_owner_contents', 'multi_owner_prevalence',
                            'n_reused_contents_with_one_known_owner', 'n_contents_with_missing_owner_information'],
            con.execute('''SELECT count(*) FILTER (WHERE owner_count >= 2),
                avg((owner_count >= 2)::INTEGER),
                count(*) FILTER (WHERE repo_count >= 2 AND owner_count = 1),
                count(*) FILTER (WHERE missing_owner) FROM counts''').fetchone()))
    # Scope is certified only by the locally reproduced, checksum-verified provenance.
    provenance = ROOT / 'data/processed/reproduction.json'
    if provenance.exists():
        record = json.loads(provenance.read_text())
        if (record.get('input_path') == metrics['input_path'] and
                record.get('output_rows') == metrics['n_rows'] and
                record.get('distinct_contents') == n and record.get('all_source_checksums_verified')):
            metrics['data_scope'] = 'full'
            metrics['provenance'] = 'data/processed/reproduction.json'
    labels = ['0 (unknown)', '1', '2', '3–5', '6–10', '11–50', '51–100', '101+']
    fig, axes = plt.subplots(1, 2 if owners else 1, figsize=(13 if owners else 7, 5.5), squeeze=False)
    for ax, column, title in zip(axes[0], ['repo_count', 'owner_count'], ['Repositories per content', 'Known owners per content']):
        bins = dict(con.execute(f'''SELECT CASE WHEN {column} = 0 THEN 0
            WHEN {column} = 1 THEN 1 WHEN {column} = 2 THEN 2
            WHEN {column} <= 5 THEN 3 WHEN {column} <= 10 THEN 4
            WHEN {column} <= 50 THEN 5 WHEN {column} <= 100 THEN 6 ELSE 7 END AS bin,
            count(*) FROM counts GROUP BY bin''').fetchall())
        require(sum(bins.values()) == n, 'Distribution coverage mismatch.')
        start = 0 if column == 'owner_count' else 1
        frequencies = [bins.get(i, 0) for i in range(start, 8)]
        bars = ax.bar(labels[start:], frequencies, color='#3974a5')
        ax.set_yscale('log')
        ax.set_ylabel('Number of distinct contents (log scale)')
        ax.set_xlabel(title)
        ax.tick_params(axis='x', rotation=30)
        for bar, frequency in zip(bars, frequencies):
            if frequency:
                ax.annotate(f'{frequency:,}', (bar.get_x() + bar.get_width()/2, frequency),
                            xytext=(0, 4), textcoords='offset points', ha='center', fontsize=8)
        ax.set_ylim(top=max(frequencies) * 5)
    fig.suptitle(f"GitSkills reuse prevalence — {metrics['data_scope']} data\nAll {n:,} distinct contents; exact-file hashes")
    fig.tight_layout()
    output = ROOT / 'data/analysis'
    output.mkdir(parents=True, exist_ok=True)
    columns = 'content_hash, repo_count' + (', owner_count' if owners else '')
    con.sql(f'SELECT {columns} FROM counts ORDER BY content_hash').write_csv(str(output / 'reuse_by_content.csv'), header=True)
    exported = con.read_csv(str(output / 'reuse_by_content.csv'))
    require(exported.count('*').fetchall()[0][0] == n, 'Export row count mismatch.')
    exported.create_view('exported')
    require(scalar('SELECT count(DISTINCT content_hash) FROM exported') == n,
            'Export content uniqueness mismatch.')
    metrics['validation_status'] = 'passed'
    with (output / 'reuse_summary.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value'])
        writer.writerows(metrics.items())
    fig.savefig(output / 'reuse_distribution.png', dpi=200)
    plt.close(fig)
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
