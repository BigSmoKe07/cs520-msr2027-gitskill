"""Measure how concentrated cross-repository skill reuse is (RQ1, Task 3).

Run: .venv/bin/python scripts/analyze_reuse_concentration.py

Input is the Task 1 table, one row per distinct content-repository pair. Top-k
groups take the ceil(k * n) contents with the most repositories; owner shares
rank contents by owner count instead. Tied contents have equal counts, so
shares do not depend on tie order. Definitions and results are in
data/analysis/concentration.md.
"""

import csv
import json
import math
import os
import tempfile
from fractions import Fraction
from pathlib import Path

import duckdb

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'gitskills-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np  # installed as a matplotlib dependency

ROOT = Path(__file__).resolve().parents[1]
TOP_PERCENTS = ('0.1', '1', '5', '10')
TOP_COUNTS = (10, 100, 1000)


def gini(values):
    """Gini coefficient of nonnegative values given in any order."""
    x = np.sort(values)
    return float((len(x) + 1 - 2 * x.cumsum().sum() / x.sum()) / len(x))


def main():
    assert gini(np.array([5, 5, 5])) == 0 and math.isclose(gini(np.array([0, 0, 0, 4])), 0.75)
    source = ROOT / 'data/processed/rq1_skill_repository_owners.parquet'
    if not source.exists():
        raise SystemExit(f'Missing {source.relative_to(ROOT)}; run scripts/build_reuse_table.py first.')
    con = duckdb.connect()
    con.read_parquet(str(source)).create_view('pairs')
    counts = con.execute('''
        SELECT count(DISTINCT repository_id) AS repo_count,
               count(DISTINCT owner_id) AS owner_count
        FROM pairs GROUP BY content_hash
    ''').fetchnumpy()
    repos = np.sort(counts['repo_count'])[::-1]
    owners = np.sort(counts['owner_count'])[::-1]
    copies = repos - 1  # repositories beyond the first; zero for single-repository contents
    n = len(repos)

    # Stop on a partial or stale table instead of reporting a different population.
    expected = json.loads((ROOT / 'data/processed/validation.json').read_text())
    if (int(repos.sum()), n) != (expected['output_rows'], expected['distinct_contents']):
        raise ValueError('Input does not match data/processed/validation.json; rebuild the Task 1 table.')
    if (counts['owner_count'] < 1).any() or (counts['owner_count'] > counts['repo_count']).any():
        raise ValueError('Owner counts must be between 1 and the repository count.')

    metrics = {
        'input_path': str(source.relative_to(ROOT)),
        'n_contents': n,
        'n_reused_contents': int((repos >= 2).sum()),
        'repository_occurrences': int(repos.sum()),
        'owner_occurrences': int(owners.sum()),
        'cross_repository_copies': int(copies.sum()),
    }
    groups = [(f'top_{k}_contents', k) for k in TOP_COUNTS]
    groups += [(f'top_{p}pct', math.ceil(Fraction(p) * n / 100)) for p in TOP_PERCENTS]
    for name, k in groups:
        metrics[f'{name}_n'] = k
        metrics[f'{name}_min_repo_count'] = int(repos[k - 1])
        metrics[f'{name}_share_repository_occurrences'] = float(repos[:k].sum() / repos.sum())
        metrics[f'{name}_share_owner_occurrences'] = float(owners[:k].sum() / owners.sum())
        metrics[f'{name}_share_cross_repository_copies'] = float(copies[:k].sum() / copies.sum())
    for target in (50, 80):
        # Integer comparison avoids rounding at the exact target share.
        k = int(np.argmax(copies.cumsum() * 100 >= target * copies.sum())) + 1
        metrics[f'contents_for_{target}pct_of_copies'] = k
        metrics[f'fraction_of_contents_for_{target}pct_of_copies'] = k / n
    metrics['gini_repo_count_all_contents'] = gini(repos)
    metrics['gini_repo_count_reused_contents'] = gini(repos[repos >= 2])
    shares = [metrics[f'{name}_share_cross_repository_copies'] for name, _ in groups]
    if shares != sorted(shares) or not 0 < shares[0] <= shares[-1] <= 1:
        raise ValueError('Top-k shares must grow with k and stay within (0, 1].')
    metrics['validation_status'] = 'passed'

    output = ROOT / 'data/analysis'
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'concentration_metrics.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value'])
        writer.writerows(metrics.items())

    # Log-spaced ranks keep the curves exact at plotted points without drawing 1.9M points.
    idx = np.unique(np.geomspace(1, n, 2000).astype(int)) - 1
    rank = idx + 1
    top1 = metrics['top_1pct_n']
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for values, label in ((repos, 'Repository occurrences'), (owners, 'Owner occurrences'),
                          (copies, 'Cross-repository copies (repositories beyond the first)')):
        ax.plot(rank / n, values.cumsum()[idx] / values.sum(), label=label)
    ax.axvline(0.01, color='grey', linestyle=':', linewidth=1)
    ax.annotate(f"Top 1% ({top1:,} contents, ≥{metrics['top_1pct_min_repo_count']} repositories):\n"
                f"{metrics['top_1pct_share_repository_occurrences']:.1%} of repository occurrences\n"
                f"{metrics['top_1pct_share_cross_repository_copies']:.1%} of cross-repository copies",
                (0.01, 0.03), xytext=(6, 0), textcoords='offset points', fontsize=8)
    ax.set_xscale('log')
    ax.set_ylim(0, 1)
    ax.set_xlabel('Top fraction of distinct contents, ranked by count (log scale)')
    ax.set_ylabel('Cumulative share held')
    ax.legend(loc='upper left', fontsize=8)
    ax.set_title(f'GitSkills reuse concentration: all {n:,} distinct contents')
    fig.tight_layout()
    fig.savefig(output / 'concentration_curve.png', dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.loglog(rank, repos[idx], label='Repositories per content')
    ax.loglog(rank, owners[idx], label='Owners per content')
    ax.axvline(top1, color='grey', linestyle=':', linewidth=1)
    ax.annotate(f'Top 1% cutoff (rank {top1:,})', (top1, repos[0]), xytext=(4, -10),
                textcoords='offset points', fontsize=8)
    ax.set_xlabel('Content rank (log scale)')
    ax.set_ylabel('Count (log scale)')
    ax.legend(fontsize=8)
    ax.set_title('Rank-frequency of skill reuse (exact-file hashes)')
    fig.tight_layout()
    fig.savefig(output / 'concentration_rank_frequency.png', dpi=200)
    plt.close(fig)
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
