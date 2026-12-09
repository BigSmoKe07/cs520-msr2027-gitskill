"""RQ2 Member 2: representative skill structure and reuse (full data).

Run: .venv/bin/python scripts/analyze_structure.py
Consumes existing reuse_by_content.csv; never recalculates or changes Q1 data.
Missing flags remain NULL. Main resource comparisons require both resource flags
and a known, untruncated composition. See data/analysis/structure_analysis.md.
"""

import csv
import hashlib
import json
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
# Keep plotting caches inside the ignored project environment.
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.venv/structure-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SCOPES = {
    'main_untruncated': 'resources_known AND composition_truncated = 0',
    'including_truncated': 'resources_known AND composition_truncated IN (0, 1)',
    'untruncated_no_conflicts': 'resources_known AND composition_truncated = 0 AND NOT any_resource_conflict',
    'including_truncated_no_conflicts': 'resources_known AND composition_truncated IN (0, 1) AND NOT any_resource_conflict',
}
BODY_BINS = [(0, 500), (500, 1000), (1000, 2500), (2500, 5000),
             (5000, 10000), (10000, 20000), (20000, None)]
GROUP_STATS = '''count(*) AS n_contents, avg(repo_count) AS mean_repo_count,
    median(repo_count) AS median_repo_count,
    quantile_cont(repo_count, .95) AS p95_repo_count,
    quantile_cont(repo_count, .99) AS p99_repo_count,
    max(repo_count) AS max_repo_count,
    count(*) FILTER(WHERE repo_count >= 2) AS n_reused_contents,
    avg((repo_count >= 2)::INTEGER) AS reuse_prevalence'''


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


def main():
    out = ROOT / 'data/analysis'
    processed = ROOT / 'data/processed'
    reuse = out / 'reuse_by_content.csv'
    manifest_path = ROOT / 'data/download_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest_files = [f for f in manifest['files'] if f['path'].startswith('data/artifacts/')]
    require(len(manifest_files) == 31, 'Unexpected artifact manifest.')
    expected = {ROOT / 'data/raw' / Path(f['path']).relative_to('data') for f in manifest_files}
    require(set((ROOT / 'data/raw/artifacts').glob('*.parquet')) == expected, 'Raw file set differs from manifest.')
    print('Verifying all artifact sizes and SHA-256 hashes...', flush=True)
    for f in manifest_files:
        path = ROOT / 'data/raw' / Path(f['path']).relative_to('data')
        require(path.stat().st_size == f['size'] and file_hash(path) == f['sha256'], f'Invalid source: {path}')
    protected = [reuse, processed / 'rq1_skill_repository_owners.parquet']
    initial_hashes = {str(p.relative_to(ROOT)): file_hash(p) for p in protected}
    c = duckdb.connect()
    c.execute(f"SET temp_directory='{ROOT}/data/raw/.structure_duckdb_tmp'")

    def rows(sql):
        result = c.execute(sql)
        columns = [x[0] for x in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]

    def scalar(sql):
        return c.execute(sql).fetchall()[0][0]

    raw_columns = {r[0] for r in c.execute(f"DESCRIBE SELECT * FROM read_parquet('{ROOT}/data/raw/artifacts/*.parquet')").fetchall()}
    require({'file_sha', 'dedup_primary', 'body_chars', 'has_scripts', 'has_references',
             'composition_truncated', 'composition_fetched'} <= raw_columns, 'Required raw columns missing.')
    c.execute(f'''CREATE TEMP TABLE raw AS SELECT file_sha AS content_hash,
        dedup_primary, body_chars, has_scripts, has_references,
        composition_truncated, composition_fetched
        FROM read_parquet('{ROOT}/data/raw/artifacts/*.parquet')''')
    c.read_csv(str(reuse)).create_view('reuse')
    require(scalar("SELECT count(*) FROM raw WHERE content_hash IS NULL OR NOT regexp_full_match(content_hash, '[0-9a-f]{40}')") == 0, 'Invalid content hashes.')
    require(scalar('SELECT count(*) FROM reuse') == scalar('SELECT count(DISTINCT content_hash) FROM reuse'), 'Duplicate reuse keys.')
    require(scalar('''SELECT count(*) FROM reuse WHERE content_hash IS NULL OR repo_count IS NULL
        OR repo_count < 1 OR owner_count IS NULL OR owner_count < 1 OR owner_count > repo_count''') == 0, 'Invalid reuse counts.')
    require(scalar('''SELECT count(*) FROM (SELECT content_hash FROM raw GROUP BY 1
        HAVING count(*) FILTER(WHERE dedup_primary=1)<>1)''') == 0, 'Representative uniqueness failed.')
    c.execute('''CREATE TEMP TABLE representatives AS SELECT * FROM raw WHERE dedup_primary=1''')
    for left, right in [('reuse', 'representatives'), ('representatives', 'reuse')]:
        require(scalar(f'SELECT count(*) FROM {left} ANTI JOIN {right} USING(content_hash)') == 0, 'Content coverage mismatch.')
    require(scalar('''SELECT count(*) FROM raw WHERE body_chars < 0
        OR has_scripts NOT IN (0,1) OR has_references NOT IN (0,1)
        OR composition_truncated NOT IN (0,1)''') == 0, 'Invalid structure values.')
    c.execute('''CREATE TEMP TABLE conflicts AS SELECT content_hash,
        count(DISTINCT has_scripts)>1 AS scripts_conflict,
        count(DISTINCT has_references)>1 AS references_conflict,
        count(DISTINCT body_chars)>1 AS body_conflict
        FROM raw GROUP BY content_hash''')
    c.execute('''CREATE TEMP TABLE features AS SELECT r.content_hash, u.repo_count, u.owner_count,
        r.body_chars, r.has_scripts, r.has_references, r.composition_truncated,
        r.composition_fetched, f.scripts_conflict, f.references_conflict,
        (f.scripts_conflict OR f.references_conflict) AS any_resource_conflict,
        (r.has_scripts IS NOT NULL AND r.has_references IS NOT NULL) AS resources_known
        FROM representatives r JOIN reuse u USING(content_hash) JOIN conflicts f USING(content_hash)''')
    n = scalar('SELECT count(*) FROM reuse')
    require(scalar('SELECT count(*) FROM features') == n == scalar('SELECT count(DISTINCT content_hash) FROM features'), 'Join multiplied records.')
    target = processed / 'rq2_structure_features.parquet'
    c.sql('SELECT * FROM features ORDER BY content_hash').write_parquet(str(target), compression='zstd')
    c.read_parquet(str(target)).create_view('saved')
    require(scalar('''SELECT count(*) FROM ((SELECT * FROM features EXCEPT SELECT * FROM saved)
        UNION ALL (SELECT * FROM saved EXCEPT SELECT * FROM features))''') == 0, 'Parquet round-trip mismatch.')
    c.sql('SELECT * FROM saved ORDER BY content_hash LIMIT 20').write_csv(str(out / 'structure_features_preview.csv'), header=True)

    body = []
    for lo, hi in BODY_BINS:
        predicate = f'body_chars >= {lo}' + (f' AND body_chars < {hi}' if hi is not None else '')
        label = f'{lo:,}–<{hi:,}' if hi is not None else f'{lo:,}+'
        stats = rows(f'SELECT {GROUP_STATS} FROM features WHERE {predicate}')[0]
        body.append(dict(bin=label, lower_inclusive=lo, upper_exclusive=hi, **stats))
    valid_body = scalar('SELECT count(*) FROM features WHERE body_chars IS NOT NULL AND body_chars >= 0')
    require(sum(r['n_contents'] for r in body) == valid_body, 'Body bin coverage failed.')
    write_csv(out / 'structure_body_groups.csv', body)
    correlations = []
    for name, predicate in [('all_valid_representatives', 'body_chars IS NOT NULL AND body_chars>=0')]:
        stats = rows(f'''WITH ranks AS (SELECT
            rank() OVER(ORDER BY body_chars)+(count(*) OVER(PARTITION BY body_chars)-1)/2.0 AS x,
            rank() OVER(ORDER BY repo_count)+(count(*) OVER(PARTITION BY repo_count)-1)/2.0 AS y
            FROM features WHERE {predicate})
            SELECT count(*) AS n_contents, corr(x,y) AS spearman_repo_count FROM ranks''')[0]
        correlations.append(dict(feature='body_chars', scope=name, **stats))
    write_csv(out / 'structure_correlations.csv', correlations)

    resource_groups, scopes, contrasts = [], [], []
    missing = scalar('SELECT count(*) FROM features WHERE NOT resources_known')
    for scope, predicate in SCOPES.items():
        included = scalar(f'SELECT count(*) FROM features WHERE {predicate}')
        scopes.append(dict(scope=scope, n_total=n, n_included=included, n_excluded=n-included,
            n_missing_either_resource_flag=missing,
            n_known_flags_unknown_truncation=scalar('SELECT count(*) FROM features WHERE resources_known AND composition_truncated IS NULL'),
            n_known_flags_truncated=scalar('SELECT count(*) FROM features WHERE resources_known AND composition_truncated=1'),
            n_conflicts_excluded_after_other_filters=scalar(f"SELECT count(*) FROM features WHERE resources_known AND composition_truncated {'=0' if scope.startswith(('main','untruncated')) else 'IN (0,1)'} AND any_resource_conflict") if 'no_conflicts' in scope else 0))
        for feature in ['has_scripts', 'has_references']:
            groups = rows(f'''SELECT {feature} AS resource_present, {GROUP_STATS}
                FROM features WHERE {predicate} GROUP BY {feature} ORDER BY {feature}''')
            require([g['resource_present'] for g in groups] == [0, 1], 'Missing resource comparison group.')
            require(sum(g['n_contents'] for g in groups) == included, 'Resource group coverage failed.')
            resource_groups.extend(dict(feature=feature, scope=scope, **g) for g in groups)
            no, yes = groups
            contrasts.append(dict(feature=feature, scope=scope, n_contents=included,
                reuse_prevalence_difference_pp=100*(yes['reuse_prevalence']-no['reuse_prevalence']),
                mean_repo_count_difference=yes['mean_repo_count']-no['mean_repo_count'],
                reuse_prevalence_ratio=yes['reuse_prevalence']/no['reuse_prevalence']))
    write_csv(out / 'structure_resource_groups.csv', resource_groups)
    write_csv(out / 'structure_scopes.csv', scopes)
    write_csv(out / 'structure_sensitivity.csv', contrasts)

    chart_records = {}
    def plot_groups(filename, title, xlabel, groups, labels):
        fig, axes = plt.subplots(1, 2, figsize=(13, 6))
        for ax, key, ylabel, multiplier in [(axes[0], 'reuse_prevalence', 'Contents in 2+ repositories (%)', 100),
                (axes[1], 'mean_repo_count', 'Mean number of repositories', 1)]:
            values = [g[key]*multiplier for g in groups]
            bars = ax.bar(range(len(groups)), values, color='#3974a5')
            ax.set_xticks(range(len(groups)), [f'{label}\nn={g["n_contents"]:,}' for label,g in zip(labels,groups)], fontsize=8)
            ax.tick_params(axis='x', rotation=25 if len(groups)>2 else 0)
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            ax.grid(axis='y', alpha=.2)
            ax.set_axisbelow(True)
            ax.set_ylim(0, max(values)*1.22)
            for bar, value in zip(bars,values):
                ax.annotate(f'{value:.2f}', (bar.get_x()+bar.get_width()/2, value),
                    xytext=(0,4), textcoords='offset points', ha='center', fontsize=9)
        fig.suptitle(title)
        fig.text(.5,.015, 'Full GitSkills data; one representative per content; descriptive associations, not causal effects.', ha='center', fontsize=9)
        fig.tight_layout(rect=(0,.05,1,.94))
        fig.savefig(out / filename, dpi=180)
        plt.close(fig)
        chart_records[filename] = dict(n_contents=sum(g['n_contents'] for g in groups),
            plotted_reuse_prevalence=[g['reuse_prevalence'] for g in groups],
            plotted_mean_repo_count=[g['mean_repo_count'] for g in groups])
    # Plot from the persisted CSVs so the displayed values match delivered tables.
    def read_groups(filename):
        return rows(f"SELECT * FROM read_csv('{out / filename}')")
    saved_body = read_groups('structure_body_groups.csv')
    plot_groups('structure_body_reuse.png', 'Body length and reuse', 'Body length (characters; upper bounds exclusive)', saved_body, [g['bin'] for g in saved_body])
    saved_resources = read_groups('structure_resource_groups.csv')
    for feature, noun in [('has_scripts', 'scripts'), ('has_references', 'references')]:
        groups = [g for g in saved_resources if g['feature']==feature and g['scope']=='main_untruncated']
        plot_groups(f'structure_{noun}_reuse.png', f'Bundled {noun} and reuse — untruncated, known resources',
            f'Representative bundled {noun}', groups, [f'Without {noun}', f'With {noun}'])
    from PIL import Image
    for name, info in chart_records.items():
        with Image.open(out / name) as im:
            im.verify()
        with Image.open(out / name) as im:
            info['image_size'] = list(im.size)
    for path in protected:
        require(file_hash(path) == initial_hashes[str(path.relative_to(ROOT))], 'Q1 input was changed.')
    # Independently recompute every delivered group statistic from the saved
    # content table using NumPy, rather than reusing the aggregation SQL.
    import numpy as np
    array = np.array(c.execute('''SELECT repo_count, body_chars, has_scripts,
        has_references, composition_truncated, any_resource_conflict FROM saved''').fetchall(), dtype=float)
    repo, length, scripts, references, truncated, conflict = array.T
    verified_groups = 0

    def verify_stats(record, mask):
        nonlocal verified_groups
        values = repo[mask]
        require(len(values) == record['n_contents'], 'Independent group size mismatch.')
        expected_stats = dict(mean_repo_count=np.mean(values), median_repo_count=np.median(values),
            p95_repo_count=np.quantile(values,.95), p99_repo_count=np.quantile(values,.99),
            max_repo_count=np.max(values), n_reused_contents=np.sum(values>=2),
            reuse_prevalence=np.mean(values>=2))
        for key, expected_value in expected_stats.items():
            require(math_isclose(float(record[key]), float(expected_value)), f'Independent {key} mismatch.')
        verified_groups += 1

    for record in saved_body:
        hi = record['upper_exclusive']
        verify_stats(record, (length >= record['lower_inclusive']) & ((length < hi) if hi is not None else True))
    known = ~np.isnan(scripts) & ~np.isnan(references)
    for record in saved_resources:
        scope = record['scope']
        mask = known & (np.isin(truncated,[0,1]) if scope.startswith('including') else truncated==0)
        if 'no_conflicts' in scope:
            mask &= conflict==0
        flag = scripts if record['feature']=='has_scripts' else references
        verify_stats(record, mask & (flag==record['resource_present']))

    def average_ranks(values):
        _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
        end = np.cumsum(counts)
        return (end - (counts-1)/2)[inverse]

    independent_rho = float(np.corrcoef(average_ranks(length), average_ranks(repo))[0,1])
    require(math_isclose(independent_rho, correlations[0]['spearman_repo_count']), 'Independent Spearman mismatch.')
    summary = dict(data_scope='full', raw_rows=scalar('SELECT count(*) FROM raw'),
        unique_contents=n, valid_body_contents=valid_body, missing_body_contents=n-valid_body,
        missing_either_resource_flag=missing,
        contents_with_observed_scripts_conflict=scalar('SELECT count(*) FROM features WHERE scripts_conflict'),
        contents_with_observed_references_conflict=scalar('SELECT count(*) FROM features WHERE references_conflict'),
        any_resource_conflicts=scalar('SELECT count(*) FROM features WHERE any_resource_conflict'),
        body_conflicts=scalar('SELECT count(*) FROM conflicts WHERE body_conflict'),
        body_spearman_repo_count=correlations[0]['spearman_repo_count'],
        feature_table=str(target.relative_to(ROOT)), validation_status='passed')
    (out / 'structure_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    audit = dict(status='passed', source_manifest=str(manifest_path.relative_to(ROOT)),
        manifest_sha256=file_hash(manifest_path), verified_artifact_files=len(manifest_files),
        verified_artifact_bytes=sum(f['size'] for f in manifest_files),
        preserved_q1_input_sha256=initial_hashes,
        representative_uniqueness='passed', bidirectional_content_coverage='passed',
        join_cardinality='passed', output_parquet_roundtrip='passed',
        group_and_bin_coverage='passed', missing_flags_preserved=True,
        output_features_sha256=file_hash(target), chart_data=chart_records,
        independent_numpy_checks=dict(group_statistics_verified=verified_groups,
            full_sample_spearman=independent_rho, status='passed'),
        scope_exclusion_counts=scopes, summary=summary,
        conflict_detection='Distinct non-null flags across ALL raw occurrences; unknown values are not disagreements.',
        raw_missingness=rows('''SELECT dedup_primary, count(*) AS n_rows,
            count(*) FILTER(WHERE body_chars IS NULL) AS missing_body,
            count(*) FILTER(WHERE has_scripts IS NULL) AS missing_scripts,
            count(*) FILTER(WHERE has_references IS NULL) AS missing_references
            FROM raw GROUP BY dedup_primary ORDER BY dedup_primary'''),
        resource_status=rows('''SELECT composition_fetched, composition_truncated,
            count(*) AS n_contents FROM features GROUP BY ALL ORDER BY n_contents DESC'''))
    (out / 'structure_audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print(json.dumps(summary, indent=2), flush=True)
    print(json.dumps(contrasts, indent=2), flush=True)


def math_isclose(a, b):
    import math
    return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12)


if __name__ == '__main__':
    main()
