# RQ2 description length and readability

Member 1 examines whether skills with shorter or simpler descriptions are
reused more frequently. The analysis uses one observation per unique skill
content, with reuse measured by the number of distinct repositories containing
the exact main file. Owner counts provide a second measure of spread.

The full-data results provide little support for the idea that shorter,
simpler descriptions are more widely reused. Length has almost no overall
rank association with repository count, and higher estimated readability has
a weak negative association.

Member 4 has since fitted these features alongside skill structure and
repository characteristics, and reports a clear negative association where the
rank coefficients below show almost none: one standard deviation more
description length goes with 0.74 to 0.89 times the repository count across
five models. The two results measure different things rather than disagreeing.
Two facts sit behind the gap. In that model sample 84.7% of contents are in a
single repository, so the ranks are mostly ties and a monotone ordering barely
exists, while an incidence rate ratio tracks a mean the long tail dominates.
And the group means below are not monotone: mean repositories rise from 1.4583
under five words to 1.8350 at 20 to 40, then fall to 1.1868 above 320, with
34.4% of described contents above 40 words. Member 4's term is also conditional
on body size and bundled files, which the rank coefficients here are not, and no
count model was fitted on description length alone, so which of these drives the
difference is not established. Read the coefficients below as the strength of an
ordering over all contents, and Member 4's as a conditional effect on the
expected number of copies: [modeling_analysis.md](modeling_analysis.md).

## Results

The feature table covers all **1,877,981** unique contents. Of these,
**1,648,761** have nonblank descriptions, **229,220** have missing or blank
descriptions, and **1,502,717** meet the readability eligibility rule. The
typical available description has a median of **29 words** and **207
characters**. The median eligible readability estimate is **44.35**.

| Description feature | Contents compared | Spearman correlation with repository count | With owner count |
| --- | ---: | ---: | ---: |
| Word count | 1,648,761 | -0.0185 | -0.0094 |
| Character count | 1,648,761 | -0.0069 | 0.0023 |
| Estimated Flesch Reading Ease | 1,502,717 | -0.0626 | -0.0618 |

Description length has a non-monotonic relationship with the chance of any
reuse. Contents with 10–19 words have a **17.1%** reuse rate, compared with
**12.3%** for descriptions under five words and **13.0%** for those with
80–159 words. The rate drops to **7.1%** for 320 or more words, but this last
group has only 637 contents. This pattern does not justify a general rule
that shorter descriptions are always better.

![Reuse rate by description length](description_length_reuse.png)

Higher estimated readability does not correspond to more reuse in the full
eligible set. For example, scores from 0 to below 30 have a **19.1%** reuse
rate, compared with **13.3%** for scores from 70 to below 80. The overall rank
association is nevertheless weak. Technical content and other characteristics
could explain this relationship; it does not imply that making descriptions
harder to read causes greater reuse.

![Reuse rate by estimated readability](description_readability_reuse.png)

Sensitivity checks show similarly small associations. Excluding contents
above the 99th percentile of reuse (more than 13 repositories), the word-count
and readability correlations are **-0.0147** and **-0.0603**. For descriptions
with at least 30 words they are **-0.0314** and **-0.0761**. Restricting to valid
front matter gives **-0.0185** and **-0.0612**. Among already-reused contents,
both relationships are near zero (**-0.0054** and **0.0155**), suggesting the
full-population readability pattern mainly concerns the distinction between
single-repository and reused contents rather than the extent of copying
among reused contents.

Contents without descriptions have an **18.74%** reuse rate, versus **15.96%**
for those with descriptions. The feature comparisons therefore describe the
available-description subset; missingness may affect how well these findings
generalize to all skills. Repository counts capture exact-file presence,
including forks, and do not prove adoption or identify the original author.

## Presentation wording

> For my part of RQ2, I examined whether description length and readability
> are associated with skill reuse. I created features for all 1.88 million
> unique skill contents, including word count, character count, and an
> estimated readability score where suitable. I then compared those features
> with the number of repositories containing each skill. Description length
> had almost no overall relationship with reuse, and readability had only a
> weak negative relationship. We therefore found little support for the idea
> that shorter, simpler descriptions are reused more often. These results
> describe associations and do not establish cause and effect.

## Data preparation

Descriptions come from the `description` field on the raw artifacts table's
`dedup_primary = 1` representative. The script verifies that every content in
the RQ1 table has exactly one representative, then joins on `content_hash`.
Representative records supply descriptions only: reuse counts still include
all repositories from the cleaned RQ1 table. A representative repository is
not assumed to be the original author or source.

Missing or blank descriptions remain in the feature table, with missing
length and readability values. Each comparison uses the contents with an
available value for that feature. Missing descriptions are not zero-length
observations. There are also 691 nonblank descriptions with no alphabetic
words, including literal placeholders such as `>` and `|`. They retain their
observed character counts and zero word counts, and receive no readability
score. Excluding these records changes the word-count correlation from
-0.0185 to -0.0188 and the character-count correlation from -0.0069 to -0.0071,
leaving the interpretation unchanged. Other than the documented readability eligibility filter, the
main analysis retains files with invalid front matter and forked repositories,
consistent with RQ1.

## Feature definitions

| Column | Definition |
| --- | --- |
| `content_hash` | Exact main-file content identifier; join key for Member 4 |
| `repo_count` | Number of distinct repositories containing that content |
| `owner_count` | Number of distinct repository owner accounts |
| `description` | Original extracted description, unchanged |
| `frontmatter_valid` | Raw front-matter validity flag |
| `description_present` | Description is neither null nor blank |
| `description_chars` | Unicode character count after trimming outer whitespace; internal whitespace and punctuation count |
| `description_words` | Unicode alphabetic tokens; internal apostrophes stay in a word; hyphenated terms split; standalone numbers and underscores are excluded |
| `description_sentences` | Nonempty word-containing segments separated by `. ! ? 。 ！ ？`, with a minimum of one |
| `ascii_letter_share` | ASCII alphabetic characters divided by all alphabetic characters |
| `readability_eligible` | At least three words and at least 90% ASCII letters |
| `flesch_reading_ease` | Estimated English Flesch Reading Ease for eligible descriptions; otherwise null |

The readability formula is
`206.835 - 1.015 × (words / sentences) - 84.6 × (estimated syllables / words)`.
Estimated syllables equal one plus the number of US English hyphenation
boundaries returned by Pyphen 0.18.1 for each word. These boundaries approximate
syllables; this is not a pronunciation-dictionary measurement. Higher scores
indicate easier text. Raw scores are retained even outside the usual 0–100
range.

The ASCII filter removes many descriptions that are unsuitable for an English
formula, but does **not** identify English: other Latin-script languages can
pass it. Technical identifiers, abbreviations, bullet lists, and sentence
fragments can also distort scores. Readability results should therefore be
interpreted as exploratory estimates, especially for short descriptions.

## Statistical comparisons

Spearman correlations compare each feature with repository and owner counts.
They use average ranks for ties, include contents appearing in just one
repository, and weight each unique content equally. These are unadjusted
associations, not causal estimates or the combined regression assigned to
Member 4.

The correlation CSV includes five scopes for each feature: all available
values; reused contents only; descriptions with at least 30 words; contents
with repository counts no greater than the full dataset's 99th percentile;
and files with valid front matter. Each scope recomputes its ranks. The
99th-percentile threshold retains ties, so this check does not remove exactly
1% of contents. The sensitivity scopes are separate filters, not cumulative.

The two charts show the percentage of contents reused across at least two
repositories in fixed feature ranges. This makes the large population of
single-repository contents visible without an overcrowded scatterplot.
Each bar labels its sample size. Ranges include their lower bound and exclude
their upper bound. Full group counts, mean and median repository counts, and
reuse proportions are available in `description_groups.csv`.

## Reproduction and outputs

Run from the repository root after downloading raw data and building the RQ1
table:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_descriptions.py
.venv/bin/python -m unittest discover -s tests -v
```

The full feature table is
`data/processed/rq2_description_features.parquet` (excluded from Git).
Join it with other RQ2 features on `content_hash`:

```python
import duckdb
features = duckdb.read_parquet('data/processed/rq2_description_features.parquet')
features.limit(10).show()
```

Small tracked outputs in `data/analysis/` are:

- `description_features_preview.csv`: first 20 contents ordered by hash.
- `description_summary.json`: coverage, descriptive statistics, and validation status.
- `description_correlations.csv`: Spearman coefficients and sample sizes.
- `description_groups.csv`: the statistics underlying both charts.
- `description_length_reuse.png`: description length and reuse.
- `description_readability_reuse.png`: estimated readability and reuse.

The build checks representative uniqueness and coverage, content uniqueness,
reuse count bounds, missing-feature handling, finite readability scores, and
exact agreement between the in-memory table and the saved Parquet file.
Five focused measurement tests cover missing descriptions, the readability
formula, score eligibility, whitespace, and tokenization.

An additional audit is recorded in `description_audit.json`. It compared all
content identifiers, descriptions, front-matter flags, repository counts, and
owner counts with the raw tables and found no mismatches. All-row character
and presence checks passed, 5,000 deterministically sampled feature rows
matched recalculation, and all 30 correlation values matched an independent
NumPy calculation using average ranks. The audit also checked summary and
chart-group coverage and confirmed that both chart files are valid PNG images.
