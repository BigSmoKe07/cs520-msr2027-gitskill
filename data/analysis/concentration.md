# RQ1 reuse concentration

This analysis measures how much of skill reuse the most-copied contents hold,
using the RQ1 table (one row per distinct content–repository pair).

## Run

```sh
.venv/bin/python scripts/analyze_reuse_concentration.py
```

The script stops if the table's row or content count differs from
`data/processed/validation.json`. It writes to `data/analysis/`:

- `concentration_metrics.csv`: every metric below.
- `concentration_curve.png`: cumulative share held by the top fraction of
  contents.
- `concentration_rank_frequency.png`: repositories and owners per content by
  rank, on log-log axes.

## Definitions

Each content (exact file hash) has a repository count and an owner count.

- **Repository occurrences**: the sum of repository counts, equal to the
  3,127,142 content–repository pairs.
- **Owner occurrences**: the sum of owner counts (2,962,403), so one owner's
  copies count once. Owner shares rank contents by owner count.
- **Cross-repository copies**: the sum of repository count minus one
  (1,249,161), counting each content's repositories beyond its first.
- **Top k%**: the ceil(k% × 1,877,981) contents with the highest counts. Tied
  contents share a count, so tie order cannot change a share.
- **Gini coefficient**: 0 when all contents have equal repository counts, near
  1 when one content holds them all.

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

Half of all cross-repository copies come from 16,885 contents (0.90%), and 80%
from 94,860 (5.05%). The Gini coefficient of repository counts is 0.377 over
all contents and 0.522 over the 306,088 contents in two or more repositories.

## Interpretation

Reuse concentrates in a broad head of roughly 17,000–19,000 contents. The top
1%, each in at least 13 repositories, hold 21.4% of repository occurrences and
51.9% of cross-repository copies, while the top 10 hold 0.5% of copies and the
top 100 hold 2.5%. Because 83.7% of contents sit in one repository, 78.6% of
occurrences fall outside the top 1%, so concentration shows mainly in copies.

Owner shares stay within one percentage point of repository shares at every
cutoff, so owners copying a skill across their own repositories do not drive
the result. Counts fall from 951 repositories at rank 1 to 13 at rank 18,780,
then step down through small integers. We fitted no distribution and claim no
power law.

## Limitations

- Exact hashes rank each version of a skill separately. Among the 30
  most-copied contents, `pdf`, `docx`, `xlsx`, `pptx`, `skill-creator`, and
  `frontend-design` each appear twice, so skill-level concentration is likely
  higher.
- Counts measure presence, not usage or authorship. The first repository need
  not be the source.
- Forks stay in, but only 3 repositories (6 pairs) are forks and 515 (5,514
  pairs) have unknown fork status. That is at most 0.18% of pairs, so we made
  no fork-free run.
