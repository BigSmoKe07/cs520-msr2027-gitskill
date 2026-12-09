# RQ2: Repository characteristics and reuse

Research question: are skills originating from popular, older, or particular
types of repositories more widely reused?

A reused content appears in many repositories, and nothing in the data says
which repository created it. Every repository feature here is therefore an
aggregate over all repositories holding the content, never a property of one
assumed source.

## Findings

Full checksum-verified snapshot: 282,200 repositories, 3,127,142 distinct
content–repository pairs, 1,877,981 unique contents.

### Experiment 1: repository popularity

Median stars across a content's repositories has a weak positive association
with repository count (Spearman rho = 0.0995, average ranks for ties). Most of
that is an artifact: permuting stars across the content–repository rows, which
keeps every repository count and the whole star distribution but destroys each
content's link to its own repositories' stars, still gives rho = 0.0633. The binned relationship is also not
monotonic, so popularity should not be described as uniformly raising reuse.

| Median stars | Contents | Mean repositories | Reused in 2+ repositories |
| --- | ---: | ---: | ---: |
| 0–<1 | 749,755 | 2.0712 | 13.06% |
| 1–<10 | 666,449 | 1.4593 | 17.16% |
| 10–<100 | 333,352 | 1.3125 | 18.31% |
| 100–<1,000 | 78,917 | 1.3734 | 33.80% |
| 1,000–<10,000 | 45,854 | 1.1134 | 11.15% |
| 10,000+ | 2,980 | 1.3000 | 29.40% |

Prevalence peaks in the 100–<1,000 band at 33.80% and falls sharply above it;
the lowest prevalence, 11.15%, is in the 1,000–<10,000 band. The zero-star
band pairs a low 13.06% prevalence with the highest mean repository count
(2.0712) and the single most-copied content, at 951 repositories. Prevalence and mean count answer different questions about a
skewed distribution and must not be conflated. Median stars over all contents
is 1, the 90th percentile is 43, and the 99th is 1,332, so the three
right-hand bands are small and their percentages move easily.

### Experiment 2: repository age

Age is measured in days from `created_at` to a fixed reference date drawn from
the data, 2026-07-21 08:49:38, the latest parsable `pushed_at` in the
repository table. Using a date from the data rather than the run date keeps
the numbers reproducible. Median age has a weak positive association with
repository count overall (rho = 0.0800), and unlike stars most of it survives
the permutation null, which gives only 0.0246.

| Median repository age | Contents | Mean repositories | Reused in 2+ repositories |
| --- | ---: | ---: | ---: |
| 0–<180 days | 1,550,076 | 1.7554 | 16.67% |
| 180–<365 days | 196,015 | 1.3172 | 18.77% |
| 365–<730 days | 51,617 | 1.1351 | 8.66% |
| 730–<1,460 days | 33,991 | 1.1662 | 11.35% |
| 1,460–<2,920 days | 28,005 | 1.1066 | 8.03% |
| 2,920+ days | 17,603 | 1.0177 | 1.39% |

Reuse is concentrated in young repositories: 82.5% of contents sit in the
youngest band, and the oldest band is reused in 1.39% of cases. Skills are a
recent artifact type, so old repositories mostly hold one-off additions rather
than copied material.

### Experiment 3: primary language

The modal language is the one held by the most of a content's repositories,
with an alphabetical tie-break so reruns agree. `none` is GitHub's own "no
primary language detected" and is kept as its own category, not as missing.
291 distinct modal languages appear; the ten largest cover 1,744,910 contents
and the remaining 281 cover 132,397.

The mode carries the same coupling as the medians, and in a sharper form: a
content in many repositories draws more languages, so the globally common ones
win its mode more often. The null column takes the mode of languages permuted
across content–repository rows, keeping every repository count and the whole
language distribution, so it shows what the aggregation produces on its own.

| Modal language | Contents | Mean repositories | Reused in 2+ repositories | Permutation null | Excess over null |
| --- | ---: | ---: | ---: | ---: | ---: |
| HTML | 173,949 | 1.6288 | 46.12% | 23.09% | +23.03 |
| C# | 26,546 | 1.6402 | 23.75% | 24.60% | −0.85 |
| Python | 719,068 | 2.1085 | 16.83% | 20.03% | −3.20 |
| JavaScript | 154,934 | 1.4707 | 15.47% | 20.46% | −4.99 |
| Go | 34,655 | 1.2769 | 14.48% | 23.77% | −9.29 |
| TypeScript | 314,032 | 1.5260 | 10.94% | 7.02% | +3.92 |
| PowerShell | 14,748 | 1.1654 | 8.62% | 17.38% | −8.76 |
| Rust | 34,051 | 1.1782 | 7.14% | 7.29% | −0.15 |
| none | 145,249 | 1.0989 | 5.64% | 2.55% | +3.09 |
| Shell | 127,678 | 1.1119 | 4.76% | 7.45% | −2.69 |

The null reproduces about half the spread, 22.05 points against the observed
41.36, so half the apparent language effect is the aggregation. It does not
reproduce the ordering, which is what makes the rest informative. HTML is the
one language far above its null, at +23.03 points, and the only entry whose
reuse the aggregation cannot account for. Shell is low on its own terms, below
its null; Go and PowerShell are the furthest below theirs, so their low
observed rates understate how little their skills travel. Python sits 3.20
points under its null: it wins the permuted mode most often because it is the
most common language overall, so what once looked like a drift toward Python
runs the other way once the null is in place.

Language is a property of the repository, not of the skill, so even the excess
most likely separates kinds of repositories, such as documentation or catalogue
sites, rather than kinds of skills. Full statistics for all 291 languages,
including medians, P95, maxima, and the null columns, are in
`repository_languages.csv`.

### Sensitivity: aggregation artifacts and the reversal inside reused contents

| Feature | All contents | Reused only | Multi-owner only | Excluding above P99 reuse | No known forks |
| --- | ---: | ---: | ---: | ---: | ---: |
| median_stars | 0.0995 | −0.3929 | −0.5093 | 0.1272 | 0.0995 |
| **shuffled_median_stars (null)** | **0.0633** | **−0.2552** | **−0.2547** | **0.0714** | **0.0633** |
| max_stars | 0.3339 | 0.2948 | 0.2384 | 0.3107 | 0.3339 |
| median_repo_age_days | 0.0800 | −0.2256 | −0.1696 | 0.0910 | 0.0800 |
| **shuffled_median_repo_age_days (null)** | **0.0246** | **−0.0460** | **−0.0425** | **0.0259** | **0.0246** |
| max_repo_age_days | 0.3162 | 0.3242 | 0.3624 | 0.2938 | 0.3162 |

Spearman rho against repository count; `repository_correlations.csv` also has
the owner-count column and the exact n per cell.

**Every aggregate is coupled to the outcome by construction.** A content in N
repositories has its features aggregated over those same N repositories, and
the behaviour of an aggregate depends on N by itself. The two null rows above make
this concrete: stars and ages are each permuted across all 3,127,142
content–repository rows with a fixed order, independently of one another, so
every repository count and each feature's whole distribution survive and only
the content's link to its own values is destroyed. Any association left is
produced by the aggregation alone. Their n differs slightly from the observed
rows because the permutation moves the 515 metadata-less repositories' missing
values onto different contents.

Median stars flips from +0.0995 over all contents to −0.3929 among reused
contents and −0.5093 among contents in two or more owner accounts, but the
null flips too, to −0.2552 and −0.2547. Roughly two-thirds of the reused-only
reversal is therefore mechanical: medians over more repositories pull toward
the low population median, while single-repository contents keep the full
heavy tail. The observed value is still clearly below the null in both reused
scopes, and the gap is widest for multi-owner contents (−0.5093 against
−0.2547), so some genuine negative association remains. It is about half the
size the raw number suggests. **Age behaves differently, and mostly survives its null.** Median age flips
from +0.0800 to −0.2256 among reused contents, but its null moves only from
+0.0246 to −0.0460. The artifact accounts for about a third of the all-contents
figure and a fifth of the reused-only one, so most of the age association is not
median-of-N shrinkage. The contrast with stars is explained by their
distributions: stars span zero to 383,040 with a median of 1, so a median over
more repositories collapses hard toward the population median, while repository
age is bounded by GitHub's own lifetime and 82.5% of contents already sit in the
youngest band.

What the null does **not** settle is the sign, which depends on how reuse is
measured. Over all contents the rank association is positive (+0.0800); among
reused contents it is negative (−0.2256); the binned table above shows the
oldest repositories with by far the lowest chance of any reuse (1.39%); and
Member 4's adjusted model puts the coefficient marginally above one. The
permutation null rules out one specific artifact, not the sample dependence that
affects every aggregate here. Quote age with the measure attached.

**The maximum aggregates are inflated the same way, more strongly.** Drawing
more repositories raises the expected maximum of any repository property, so
`max_stars` (+0.3339) and `max_repo_age_days` (+0.3162) correlate with
repository count partly because repository count is their sample size. They
are reported as a sensitivity check only, never as the headline, and should
not be read as evidence that popular or old repositories drive reuse.

The practical rule for Member 4: treat the repository terms as coupled to the
outcome and headline the skill-level terms, which are properties of the
content itself and carry no such coupling.

Forks are effectively absent: 3 of 282,200 repositories are forks, touching
6 contents, so the `no_known_forks` scope changes nothing beyond the fifth
decimal. The fork robustness check promised in the project overview has no
material effect on this dataset.

## Aggregation method

| Decision | Choice |
| --- | --- |
| Unit of analysis | One row per `content_hash` |
| Repository set | Every repository holding the content, from the Q1 table |
| Popularity | `median_stars` primary; `max_stars`, `min_stars` as sensitivity |
| Age | `median_repo_age_days` primary; `max_repo_age_days` as sensitivity |
| Reference date | Fixed `max(pushed_at)` from the data, recorded in the audit |
| Language | Modal language, alphabetical tie-break, `none` kept as a category |
| Forks | `fork_repo_count` and `nonfork_repo_count` kept separately |
| Missing metadata | Excluded from aggregates, never read as zero |
| Artifact check | Seeded permutation nulls for stars, age, and modal language |

## Data processing

- Verify the repository source size and SHA-256 against
  `data/download_manifest.json` before reading it.
- Join `data/processed/rq1_skill_repository_owners.parquet` to the repository
  table on `repository_id = full_name`; require an unchanged row count and no
  unmatched occurrence.
- Recompute `repo_count` and `owner_count` and require them to equal Q1's
  `reuse_by_content.csv` row for row. The run also re-hashes both Q1 inputs
  afterwards and fails if either changed.
- `created_at` and `pushed_at` are stored as text upstream; parse with
  `try_cast` and fail on any value that will not parse. None do.
- `metadata_fetched` is 1 for every repository, so it does not mark coverage.
  515 repositories instead carry NULL for every metadata field. They touch
  4,881 contents, of which 674 have no metadata at all. Those contents keep
  their reuse counts and get NULL features rather than zeros.
- Keep every content in the export, singletons included. Scopes are applied
  only when computing statistics.
- Build `shuffled_median_stars`, `shuffled_median_repo_age_days`, and
  `shuffled_modal_language` from three independent fixed permutations over the
  content–repository rows (seed 20261209) and require the row count, each
  numeric total, and the per-language counts to survive them. They are
  diagnostic nulls, not features to model.

## Limitations

- Repository features describe where a content was found, not where it came
  from. The data cannot identify an original repository or author.
- Aggregates are computed over the same repositories that define the outcome,
  so part of every association here is mechanical. The permutation nulls
  measure how much: most of the star association, only a fifth of the age one.
  The modal language has its own null, built the same way; roughly half its
  spread across the top ten languages is aggregation.
- The repositories used to build these features are the same repositories that
  define the outcome, so the two are not independent by construction. This is
  clearest in the maximum aggregates.
- Only byte-identical copies are detected; edited copies are invisible.
- Language is repository-level, not skill-level.
- These are descriptive, unadjusted associations, not causal effects. Member 4
  examines them jointly.

## Outputs

| File | Contents |
| --- | --- |
| `data/processed/rq2_repository_features.parquet` | Feature table, one row per content (outside Git) |
| `repository_features_preview.csv` | First 20 rows of that table |
| `repository_correlations.csv` | Spearman rho per feature and scope |
| `repository_groups.csv` | Star and age bin statistics |
| `repository_languages.csv` | Per-language statistics, all 291 |
| `repository_stars_reuse.png` | Reuse prevalence by median stars |
| `repository_age_reuse.png` | Reuse prevalence by median repository age |
| `repository_language_reuse.png` | Reuse prevalence by modal language against its null, top 10 |
| `repository_summary.json` | Headline metrics |
| `repository_audit.json` | Every validation result and input hash |

## Reproduce

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_repositories.py
.venv/bin/python -m unittest discover -s tests -v
```
