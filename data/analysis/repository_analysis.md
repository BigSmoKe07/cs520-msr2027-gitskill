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

**The modal language is not a usable measure, and no comparison below should be
read as a finding.** A content in two repositories with two different languages
has no majority at all; both languages hold one repository each, and the
alphabetical tie-break then decides its mode. That is not a rare corner: it
decides the mode for 129,022 contents, every one of them reused, which is
42.16% of all reused contents with a known language. Earlier names win those
ties, and `C#`, `Go` and `HTML` are among the earliest of the common ones.

| Modal language | Contents | All contents | One language strictly most common | Untied contents | Permutation null |
| --- | ---: | ---: | ---: | ---: | ---: |
| HTML | 173,949 | 46.12% | 12.90% | 107,602 | 23.09% |
| C# | 26,546 | 23.75% | 16.23% | 24,164 | 24.60% |
| Python | 719,068 | 16.83% | 13.96% | 695,127 | 20.03% |
| JavaScript | 154,934 | 15.47% | 7.27% | 141,231 | 20.46% |
| Go | 34,655 | 14.48% | 4.42% | 31,008 | 23.77% |
| TypeScript | 314,032 | 10.94% | 9.86% | 310,241 | 7.02% |
| PowerShell | 14,748 | 8.62% | 4.21% | 14,068 | 17.38% |
| Rust | 34,051 | 7.14% | 3.88% | 32,898 | 7.29% |
| none | 145,249 | 5.64% | 5.64% | 145,249 | 2.55% |
| Shell | 127,678 | 4.76% | 2.16% | 124,290 | 7.45% |

Restricting to contents with one strictly most common language cuts the spread
across these ten from 41.36 points to 14.07, and HTML falls from 46.12% to
12.90%. The earlier claim that HTML repositories reuse skills about ten times
as often as Shell ones is withdrawn: the contrast depends on the tie-break,
which is the measure's own artifact. It does not vanish, since HTML still leads
Shell about six to one on untied contents, but these two columns disagree too
much for either to carry a number. The null column is no help, because it takes
the mode the same way and inherits the same bias more strongly: 55.37% of its
reused contents are tied.

The untied column is not a corrected result either. Ties occur only among
reused contents, so dropping them removes 42.16% of exactly the contents the
prevalence is about, and the remaining rates are biased down by that alone.
What the two columns together establish is that this measure cannot separate
kinds of repository from alphabetical accident, and the fix is a different
measure, not a different tie-break. Language is in any case a property of the
repository rather than of the skill. All 291 languages and all three columns are
in `repository_languages.csv`, as a diagnostic record.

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
  The modal language has its own null, built the same way, but the null inherits
  the tie-break that makes the mode unusable, so neither column supports a
  language finding.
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
| `repository_language_reuse.png` | Reuse prevalence by modal language, all against untied contents, top 10 |
| `repository_summary.json` | Headline metrics |
| `repository_audit.json` | Every validation result and input hash |

## Reproduce

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_repositories.py
.venv/bin/python -m unittest discover -s tests -v
```
