# RQ1 reuse concentration

This analysis asks whether cross-repository skill reuse is dominated by a few
contents. It uses the Task 1 table
`data/processed/rq1_skill_repository_owners.parquet`, where each row is one
distinct content–repository pair.

## Run

With the Task 1 table built (see `data/processed/README.md`), run from the
project root:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_reuse_concentration.py
```

The script stops if the table's row or content count differs from
`data/processed/validation.json`, which catches a partial or stale table.

Outputs in `data/analysis/`:

- `concentration_metrics.csv`: every metric below, as a metric/value table.
- `concentration_curve.png`: cumulative share held by the top fraction of
  contents, for repository occurrences, owner occurrences, and cross-repository
  copies.
- `concentration_rank_frequency.png`: repositories and owners per content by
  rank, on log-log axes.

## Definitions

For each distinct content (exact file hash), the repository count is the number
of distinct repositories containing it and the owner count is the number of
distinct owner accounts.

- **Repository occurrences**: the sum of repository counts, which equals the
  number of content–repository pairs (3,127,142).
- **Owner occurrences**: the sum of owner counts (2,962,403), so one owner
  copying a skill into several of their own repositories counts once. Owner
  shares rank contents by owner count, the way repository shares rank them by
  repository count.
- **Cross-repository copies**: the sum of repository count minus one
  (1,249,161). This counts repositories beyond the first for each content, so
  contents found in a single repository contribute nothing. It measures the
  volume of reuse itself.
- **Top k%**: the ceil(k% × 1,877,981) contents with the highest counts. Many
  contents tie at the cutoff, so the set is not unique, but tied contents have
  equal counts and the shares are.
- **Gini coefficient**: 0 when every content has the same repository count,
  approaching 1 when one content holds all occurrences.

## Results

| Group | Contents | Minimum repositories | Share of repository occurrences | Share of owner occurrences | Share of cross-repository copies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Top 10 contents | 10 | 555 | 0.2% | 0.2% | 0.5% |
| Top 100 contents | 100 | 192 | 1.0% | 1.0% | 2.5% |
| Top 1,000 contents | 1,000 | 81 | 4.1% | 4.1% | 10.1% |
| Top 0.1% | 1,878 | 62 | 6.0% | 6.1% | 14.9% |
| **Top 1%** | **18,780** | **13** | **21.4%** | **21.4%** | **51.9%** |
| Top 5% | 93,900 | 3 | 34.9% | 34.6% | 79.8% |
| Top 10% | 187,799 | 2 | 42.2% | 41.5% | 90.5% |

- Half of all cross-repository copies come from 16,885 contents (0.90% of
  distinct contents); 80% come from 94,860 contents (5.05%).
- The Gini coefficient of repository counts is 0.377 across all contents and
  0.522 among the 306,088 contents found in at least two repositories.

## Interpretation

Reuse is concentrated, but not dominated by a handful of skills. The top 1% of
contents, each found in at least 13 repositories, account for 21.4% of all
repository occurrences and 51.9% of all cross-repository copies. In contrast, the
ten most-copied contents account for only 0.5% of copies and the top 100 for
2.5%. Concentration comes from a broad head of roughly 17,000–19,000 contents
rather than from a few outliers.

Because 83.7% of contents appear in only one repository, most repository
occurrences (78.6%) lie outside the top 1%. Concentration is therefore much
stronger when measured on cross-repository copies than on all occurrences.

Owner-based shares are within one percentage point of repository-based shares
at every cutoff, each with contents ranked by its own count. The concentration
does not come from single owners copying a skill across their own repositories.

The rank-frequency plot shows a heavy tail: counts fall steadily from 951
repositories at rank 1 to 13 at the top-1% cutoff (rank 18,780), then step down
through small integers. No distribution was fitted, so we do not claim a power
law.

## Limitations

- Hashes detect byte-identical files only. Different versions of one skill have
  different hashes and are ranked separately; for example, among the 30
  most-copied contents, `pdf`, `docx`, `xlsx`, `pptx`, `skill-creator`, and
  `frontend-design` (front-matter names in the artifacts table) each appear
  twice. Concentration at the level of a skill, rather than an exact file, is
  likely higher than reported here.
- Counts measure presence in repositories, not usage or authorship. The first
  repository is not necessarily the original source.
- Forks are not excluded, but the source data contains almost none: 3
  repositories (6 content–repository pairs) are marked as forks and 515
  repositories (5,514 pairs) have unknown fork status. Excluding both would
  remove at most 0.18% of pairs, so no separate fork-excluded run was made.
