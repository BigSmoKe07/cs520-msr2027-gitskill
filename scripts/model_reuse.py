"""RQ2 Member 4: combined features, Spearman correlations, and negative binomial models.

Run: .venv/bin/python scripts/model_reuse.py

Consumes the three RQ2 feature tables from Members 1-3 and never rebuilds them.
Associations only: the repository features are aggregated over the same
repositories that define the outcome, so nothing here is a causal estimate.
See data/analysis/modeling_analysis.md.
"""

import csv
import gc
import hashlib
import json
import math
import os
from pathlib import Path

import duckdb
import numpy as np
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
# Keep plotting caches inside the ignored project environment.
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.venv/modeling-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

INPUTS = {
    'description': ('rq2_description_features.parquet', 'scripts/analyze_descriptions.py'),
    'structure': ('rq2_structure_features.parquet', 'scripts/analyze_structure.py'),
    'repository': ('rq2_repository_features.parquet', 'scripts/analyze_repositories.py'),
}
# Logged first: all four are heavily right-skewed counts, and zero is a real value.
CONTINUOUS = ['description_words', 'body_chars', 'median_stars', 'median_repo_age_days']
BINARY = ['has_scripts', 'has_references']
REFERENCE_LANGUAGE = 'Python'
TOP_LANGUAGES = 9
ALPHA_BRACKET = (0.5, 150.0)
ALPHA_ITERATIONS = 9
# Complete cases on every main predictor; Member 2's main resource scope is kept intact.
MAIN_SAMPLE = '''description_present AND resources_known AND composition_truncated = 0
    AND median_stars IS NOT NULL AND median_repo_age_days IS NOT NULL
    AND modal_language IS NOT NULL'''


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


def standardize(values):
    """log1p then z-score, so a coefficient reads as 'per standard deviation'."""
    logged = np.log1p(values.astype(float))
    spread = logged.std(ddof=0)
    require(spread > 0, 'A continuous predictor has no variation.')
    return (logged - logged.mean()) / spread, float(logged.mean()), float(spread)


def fit_nb(y, design, alpha):
    model = sm.GLM(y, design, family=sm.families.NegativeBinomial(alpha=alpha)).fit()
    require(model.converged, f'Negative binomial fit did not converge at alpha={alpha}.')
    return model


def profile_alpha(y, design, bracket=ALPHA_BRACKET, iterations=ALPHA_ITERATIONS):
    """Golden-section search on log alpha; the moment estimator is badly biased here.

    The dispersion is profiled rather than solved jointly because joint MLE from
    default start values collapses to the Poisson boundary on this data.
    """
    lo, hi = (math.log(b) for b in bracket)
    ratio = (math.sqrt(5) - 1) / 2
    evaluations = {}

    def llf(point):
        if point not in evaluations:
            evaluations[point] = fit_nb(y, design, math.exp(point)).llf
        return evaluations[point]

    left, right = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    for _ in range(iterations):
        if llf(left) > llf(right):
            hi, right, left = right, left, right - ratio * (right - lo)
        else:
            lo, left, right = left, right, left + ratio * (hi - left)
    best = max(evaluations, key=evaluations.get)
    # Golden section only probes the interior, so a maximum outside the bracket shows up
    # as a result pinned near one end. Refuse that rather than report a boundary value.
    margin = .02 * (math.log(bracket[1]) - math.log(bracket[0]))
    require(math.log(bracket[0]) + margin < best < math.log(bracket[1]) - margin,
            f'Dispersion hit the search bracket at alpha={math.exp(best):.4g}; widen ALPHA_BRACKET.')
    return math.exp(best), [dict(alpha=math.exp(p), log_likelihood=v)
                            for p, v in sorted(evaluations.items())]


def build_design(frame, columns, languages):
    """Model matrix plus term names; languages are dummies against the reference."""
    terms, blocks, scaling = [], [], {}
    for name in CONTINUOUS:
        values, centre, spread = standardize(frame[name])
        terms.append(f'log_{name}')
        blocks.append(values)
        scaling[f'log_{name}'] = dict(log1p_mean=centre, log1p_sd=spread)
    for name in BINARY:
        terms.append(name)
        blocks.append(frame[name].astype(float))
    if 'flesch_reading_ease' in columns:
        values = frame['flesch_reading_ease'].astype(float)
        terms.append('flesch_reading_ease_sd')
        blocks.append((values - values.mean()) / values.std(ddof=0))
        scaling['flesch_reading_ease_sd'] = dict(mean=float(values.mean()), sd=float(values.std(ddof=0)))
    collapsed = np.where(np.isin(frame['modal_language'], languages), frame['modal_language'], 'other')
    for language in sorted(set(languages) | {'other'}):
        if language == REFERENCE_LANGUAGE:
            continue
        terms.append(f'language_{language}')
        blocks.append((collapsed == language).astype(float))
    design = sm.add_constant(np.column_stack(blocks), prepend=True, has_constant='add')
    require(np.linalg.matrix_rank(design) == design.shape[1], 'The design matrix is rank deficient.')
    return design, ['intercept'] + terms, scaling


def coefficient_rows(model, terms, label, alpha, n_obs):
    lower, upper = model.conf_int().T
    return [dict(model=label, term=term, coefficient=float(b), std_error=float(se),
                 incidence_rate_ratio=float(np.exp(b)), irr_lower_95=float(np.exp(lo)),
                 irr_upper_95=float(np.exp(hi)), z=float(z), p_value=float(p),
                 alpha=alpha, n_observations=n_obs)
            for term, b, se, z, p, lo, hi in zip(terms, model.params, model.bse,
                                                 model.tvalues, model.pvalues, lower, upper)]


def main():
    out = ROOT / 'data/analysis'
    processed = ROOT / 'data/processed'
    out.mkdir(parents=True, exist_ok=True)
    for name, (filename, producer) in INPUTS.items():
        path = processed / filename
        require(path.exists(), f'Missing {name} feature table: {path.relative_to(ROOT)}. '
                               f'Build it with `.venv/bin/python {producer}` first.')
    inputs = {str((processed / f).relative_to(ROOT)): file_hash(processed / f)
              for f, _ in INPUTS.values()}

    c = duckdb.connect()

    def scalar(sql):
        return c.execute(sql).fetchall()[0][0]

    def rows(sql):
        result = c.execute(sql)
        columns = [x[0] for x in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]

    for name, (filename, _) in INPUTS.items():
        c.read_parquet(str(processed / filename)).create_view(name)
    counts = {name: scalar(f'SELECT count(*) FROM {name}') for name in INPUTS}
    n = counts['description']
    require(len(set(counts.values())) == 1, f'Feature tables disagree on row count: {counts}.')
    for name in INPUTS:
        require(scalar(f'SELECT count(DISTINCT content_hash) FROM {name}') == n,
                f'{name} has duplicate content hashes.')
    c.execute('''CREATE TEMP TABLE combined AS SELECT d.content_hash,
        d.repo_count, d.owner_count, d.description_present, d.description_words,
        d.description_chars, d.flesch_reading_ease, d.readability_eligible, d.frontmatter_valid,
        s.body_chars, s.has_scripts, s.has_references, s.resources_known,
        s.composition_truncated, s.any_resource_conflict,
        r.median_stars, r.max_stars, r.median_repo_age_days, r.modal_language,
        r.fork_repo_count, r.repos_with_metadata
        FROM description d JOIN structure s USING(content_hash) JOIN repository r USING(content_hash)''')
    require(scalar('SELECT count(*) FROM combined') == n, 'The three-way join changed the row count.')
    # Each table carries the Q1 counts; they must agree or the features describe different samples.
    require(scalar('''SELECT count(*) FROM description d JOIN structure s USING(content_hash)
        JOIN repository r USING(content_hash) WHERE d.repo_count <> s.repo_count
        OR d.repo_count <> r.repo_count OR d.owner_count <> s.owner_count
        OR d.owner_count <> r.owner_count''') == 0, 'Reuse counts disagree between feature tables.')
    require(scalar('SELECT count(*) FROM combined WHERE repo_count < 1 OR owner_count > repo_count') == 0,
            'Invalid reuse counts.')

    numeric = ['description_words', 'description_chars', 'flesch_reading_ease', 'body_chars',
               'median_stars', 'max_stars', 'median_repo_age_days']
    correlations = []
    for feature in numeric:
        for scope, predicate in [('all_available', 'true'), ('model_sample', MAIN_SAMPLE)]:
            stats = rows(f'''WITH ranked AS (
                SELECT rank() OVER(ORDER BY {feature})
                           + (count(*) OVER(PARTITION BY {feature}) - 1) / 2.0 AS x,
                       rank() OVER(ORDER BY repo_count)
                           + (count(*) OVER(PARTITION BY repo_count) - 1) / 2.0 AS y,
                       rank() OVER(ORDER BY owner_count)
                           + (count(*) OVER(PARTITION BY owner_count) - 1) / 2.0 AS z
                FROM combined WHERE {feature} IS NOT NULL AND ({predicate}))
                SELECT count(*) AS n_contents, corr(x, y) AS spearman_repo_count,
                       corr(x, z) AS spearman_owner_count FROM ranked''')[0]
            correlations.append(dict(feature=feature, scope=scope, **stats))
    write_csv(out / 'modeling_correlations.csv', correlations)

    categorical = []
    for feature in ['has_scripts', 'has_references', 'description_present']:
        categorical.extend(rows(f'''SELECT '{feature}' AS feature, {feature}::VARCHAR AS value,
            count(*) AS n_contents, avg(repo_count) AS mean_repo_count,
            median(repo_count) AS median_repo_count,
            avg((repo_count >= 2)::INTEGER) AS reuse_prevalence
            FROM combined WHERE {MAIN_SAMPLE} GROUP BY 2 ORDER BY 2'''))
    write_csv(out / 'modeling_categorical.csv', categorical)

    forks_in_sample = scalar(f'SELECT count(*) FROM combined WHERE fork_repo_count > 0 AND ({MAIN_SAMPLE})')
    exclusions = rows(f'''SELECT count(*) FILTER(WHERE NOT description_present) AS no_description,
        count(*) FILTER(WHERE NOT resources_known) AS resources_unknown,
        count(*) FILTER(WHERE composition_truncated <> 0) AS composition_truncated,
        count(*) FILTER(WHERE median_stars IS NULL) AS no_repository_metadata,
        count(*) FILTER(WHERE modal_language IS NULL) AS no_language,
        count(*) FILTER(WHERE NOT ({MAIN_SAMPLE})) AS excluded_total FROM combined''')
    # The joined table all three members' features land in, so it can be reused
    # without repeating the join. `in_model_sample` marks the rows fitted below.
    combined_path = processed / 'rq2_combined_features.parquet'
    in_sample = scalar(f'SELECT count(*) FROM combined WHERE {MAIN_SAMPLE}')
    c.sql(f'''SELECT *, ({MAIN_SAMPLE}) AS in_model_sample
        FROM combined ORDER BY content_hash''').write_parquet(str(combined_path), compression='zstd')
    c.read_parquet(str(combined_path)).create_view('saved_combined')
    require(scalar('SELECT count(*) FROM saved_combined') == n
            and scalar('SELECT count(*) FROM saved_combined WHERE in_model_sample') == in_sample
            and scalar('''SELECT count(*) FROM (
                SELECT content_hash FROM saved_combined EXCEPT SELECT content_hash FROM combined)''') == 0,
            'Combined table round-trip mismatch.')
    c.sql('SELECT * FROM saved_combined ORDER BY content_hash LIMIT 20').write_csv(
        str(out / 'modeling_combined_preview.csv'), header=True)
    combined_output = dict(path=str(combined_path.relative_to(ROOT)),
                           sha256=file_hash(combined_path), rows=n, in_model_sample=in_sample)

    frame = c.execute(f'''SELECT repo_count - 1 AS repo_extra, owner_count - 1 AS owner_extra,
        repo_count, {", ".join(CONTINUOUS + BINARY)}, flesch_reading_ease, modal_language
        FROM combined WHERE {MAIN_SAMPLE} ORDER BY content_hash''').df()
    # Every fit allocates many times the design matrix, so release DuckDB's buffers first.
    c.close()
    gc.collect()
    n_model = len(frame)
    require(n_model > 0, 'The model sample is empty.')
    languages = [language for language, _ in
                 frame['modal_language'].value_counts().head(TOP_LANGUAGES).items()]
    require(REFERENCE_LANGUAGE in languages, f'{REFERENCE_LANGUAGE} is not among the top languages.')
    y = frame['repo_extra'].to_numpy(dtype=float)
    design, terms, scaling = build_design(frame, set(frame.columns) - {'flesch_reading_ease'}, languages)
    print(f'Model sample: {n_model:,} contents, {design.shape[1]} terms', flush=True)

    # Overdispersion evidence before choosing the family.
    poisson = sm.GLM(y, design, family=sm.families.Poisson()).fit()
    require(poisson.converged, 'The Poisson fit did not converge.')
    poisson_llf = float(poisson.llf)
    pearson_ratio = float(poisson.pearson_chi2 / poisson.df_resid)
    del poisson
    gc.collect()
    print('Profiling the negative binomial dispersion...', flush=True)
    alpha, profile = profile_alpha(y, design)
    main_model = fit_nb(y, design, alpha)
    require(main_model.llf > poisson_llf, 'The negative binomial fit is not better than Poisson.')
    dispersion = dict(outcome='repo_count - 1', n_observations=n_model,
        mean=float(y.mean()), variance=float(y.var(ddof=1)),
        variance_to_mean=float(y.var(ddof=1) / y.mean()),
        zero_share=float((y == 0).mean()), maximum=float(y.max()),
        poisson_log_likelihood=poisson_llf,
        poisson_pearson_chi2_over_df=pearson_ratio,
        negative_binomial_alpha=alpha,
        negative_binomial_log_likelihood=float(main_model.llf),
        log_likelihood_gain=float(main_model.llf - poisson_llf))
    coefficients = coefficient_rows(main_model, terms, 'main', alpha, n_model)

    # Variance against mean by fitted decile: the direct case for the negative binomial.
    fitted = np.asarray(main_model.mu, dtype=float)
    del main_model
    gc.collect()
    deciles = np.clip(np.searchsorted(np.quantile(fitted, np.linspace(0, 1, 11)[1:-1]), fitted), 0, 9)
    checks = [dict(decile=int(d) + 1, n_contents=int((deciles == d).sum()),
                   observed_mean=float(y[deciles == d].mean()),
                   observed_variance=float(y[deciles == d].var(ddof=1)),
                   fitted_mean=float(fitted[deciles == d].mean()))
              for d in range(10)]
    for record in checks:
        record['poisson_variance'] = record['fitted_mean']
        record['negative_binomial_variance'] = record['fitted_mean'] + alpha * record['fitted_mean'] ** 2
    write_csv(out / 'modeling_fit_check.csv', checks)
    del fitted, deciles
    gc.collect()

    # Robustness: a trimmed outcome, an owner-based outcome, and the readability subset.
    # Each design matrix is built, fitted, and freed in turn; a single fit needs several
    # gigabytes, so holding all three at once exhausts memory.
    robustness = []

    def run_variant(label, outcome, matrix, labels, n_rows):
        variant_alpha, _ = profile_alpha(outcome, matrix)
        model = fit_nb(outcome, matrix, variant_alpha)
        coefficients.extend(coefficient_rows(model, labels, label, variant_alpha, n_rows))
        robustness.append(dict(model=label, n_observations=n_rows, alpha=variant_alpha,
                               log_likelihood=float(model.llf)))
        print(f'Fitted {label}: n={n_rows:,} alpha={variant_alpha:.3f}', flush=True)

    # Skill-only model: the repository aggregates are computed over the same repositories
    # that define the outcome, so this says which associations survive without them.
    skill_terms = ['intercept', 'log_description_words', 'log_body_chars'] + BINARY
    skill_design = design[:, [terms.index(term) for term in skill_terms]]
    run_variant('skill_features_only', y, skill_design, skill_terms, n_model)
    del skill_design
    gc.collect()

    p99 = float(np.quantile(frame['repo_count'], .99))
    trimmed = (frame['repo_count'] <= p99).to_numpy()
    trimmed_design = design[trimmed]
    run_variant('excluding_above_p99_reuse', y[trimmed], trimmed_design, terms, int(trimmed.sum()))
    del trimmed_design, trimmed
    gc.collect()
    run_variant('owner_count_outcome', frame['owner_extra'].to_numpy(dtype=float), design,
                terms, n_model)
    del design, y
    gc.collect()
    subset = frame[frame['flesch_reading_ease'].notna().to_numpy()]
    n_subset = len(subset)
    readability_design, readability_terms, readability_scaling = build_design(
        subset, set(subset.columns), languages)
    readability_outcome = subset['repo_extra'].to_numpy(dtype=float)
    del subset, frame
    gc.collect()
    run_variant('readability_subset', readability_outcome, readability_design,
                readability_terms, n_subset)
    del readability_design, readability_outcome
    gc.collect()
    write_csv(out / 'modeling_coefficients.csv', coefficients)
    write_csv(out / 'modeling_dispersion_profile.csv',
              [dict(model='main', **record) for record in profile])

    main_terms = [row for row in coefficients if row['model'] == 'main' and row['term'] != 'intercept']
    ordered = sorted(main_terms, key=lambda r: r['incidence_rate_ratio'])
    skill_set = set(skill_terms)
    fig, ax = plt.subplots(figsize=(11, 7))
    for is_skill, colour, label in [(True, '#3974a5', 'Skill feature'),
                                    (False, '#b08a3e', 'Repository feature (coupled to the outcome)')]:
        picked = [(i, r) for i, r in enumerate(ordered) if (r['term'] in skill_set) == is_skill]
        if not picked:
            continue
        ax.errorbar([r['incidence_rate_ratio'] for _, r in picked], [i for i, _ in picked],
                    xerr=[[r['incidence_rate_ratio'] - r['irr_lower_95'] for _, r in picked],
                          [r['irr_upper_95'] - r['incidence_rate_ratio'] for _, r in picked]],
                    fmt='o', color=colour, ecolor=colour, capsize=3, markersize=5, label=label)
    ax.axvline(1, color='#999999', linestyle='--', linewidth=1)
    ax.set_yticks(range(len(ordered)), [r['term'] for r in ordered], fontsize=9)
    ax.set_xscale('log')
    ax.set_xlabel('Incidence rate ratio (log scale)')
    ax.set_title(f'Negative binomial associations with extra repositories (n={n_model:,})')
    ax.legend(loc='lower right', fontsize=9)
    ax.grid(axis='x', alpha=.2)
    ax.set_axisbelow(True)
    fig.text(.5, .055, 'Continuous terms are per standard deviation of log1p, binary terms are '
                       f'present against absent, languages are against {REFERENCE_LANGUAGE}.',
             ha='center', fontsize=9)
    fig.text(.5, .015, 'Bars are 95% confidence intervals. Associations only: repository features '
                       'are aggregated over the same repositories that define the outcome.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .085, 1, 1))
    fig.savefig(out / 'modeling_coefficients.png', dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 6))
    x = [r['fitted_mean'] for r in checks]
    ax.plot(x, [r['observed_variance'] for r in checks], 'o-', color='#3974a5', label='Observed variance')
    ax.plot(x, [r['poisson_variance'] for r in checks], 's--', color='#b4584a',
            label='Poisson implies variance = mean')
    ax.plot(x, [r['negative_binomial_variance'] for r in checks], '^--', color='#4a8a5a',
            label=f'Negative binomial, alpha = {alpha:.2f}')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('Fitted mean extra repositories (decile of fitted value)')
    ax.set_ylabel('Variance of extra repositories')
    ax.set_title('Variance against mean: Poisson is far off, the negative binomial still short')
    ax.legend()
    ax.grid(alpha=.2)
    ax.set_axisbelow(True)
    fig.text(.5, .015, 'Deciles of the fitted value. The negative binomial closes most of the gap '
                       'but still understates the variance of the most-copied contents.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(out / 'modeling_overdispersion.png', dpi=180)
    plt.close(fig)

    skill_only_terms = [r for r in coefficients
                        if r['model'] == 'skill_features_only' and r['term'] != 'intercept']
    strongest = sorted(skill_only_terms,
                       key=lambda r: abs(math.log(r['incidence_rate_ratio'])), reverse=True)
    summary = dict(data_scope='full', unique_contents=n, model_sample=n_model,
        excluded_from_model=n - n_model, reference_language=REFERENCE_LANGUAGE,
        languages_modelled=sorted(languages), p99_repo_count=p99,
        readability_subset=n_subset, model_sample_contents_touching_a_fork=forks_in_sample,
        dispersion=dispersion,
        irr_scale='continuous terms per standard deviation of log1p; binary terms present '
                  'against absent; language terms against ' + REFERENCE_LANGUAGE,
        repository_terms_are_coupled_to_the_outcome=True,
        robustness=robustness,
        strongest_skill_terms=[
            dict(term=r['term'], incidence_rate_ratio=r['incidence_rate_ratio'],
                 irr_lower_95=r['irr_lower_95'], irr_upper_95=r['irr_upper_95'])
            for r in strongest],
        validation_status='passed')
    (out / 'modeling_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    preserved = {name: file_hash(ROOT / name) for name in inputs}
    require(preserved == inputs, 'A feature table changed during this run.')
    audit = dict(status='passed', input_feature_tables=preserved,
        output_combined_table=combined_output,
        row_counts=counts, join_cardinality='passed', reuse_counts_agree='passed',
        design_matrix_full_rank='passed', poisson_converged=True,
        negative_binomial_converged=True,
        dispersion_search=dict(bracket=list(ALPHA_BRACKET), iterations=ALPHA_ITERATIONS,
            method='golden section on log alpha, profile likelihood',
            why_not_joint_mle='Joint MLE from default start values collapses to the Poisson boundary.',
            evaluations=profile),
        predictor_scaling=dict(main=scaling, readability_subset=readability_scaling),
        model_sample_definition=' '.join(MAIN_SAMPLE.split()),
        exclusion_counts=exclusions,
        correlations=correlations, categorical=categorical, fit_check=checks,
        summary=summary)
    (out / 'modeling_audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
