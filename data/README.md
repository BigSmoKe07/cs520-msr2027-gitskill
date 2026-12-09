# GitSkills data

Source: https://huggingface.co/datasets/mvaccargiu/gitskills
Paper: https://arxiv.org/abs/2608.10906

Run commands from the project root. [processed/README.md](processed/README.md)
shows the `.venv` setup.

## Raw tables
RQ1 needs two tables, 6,468,877,464 bytes (6.47 GB) in all, kept out of Git:

```text
data/raw/
  artifacts/   # 31 Parquet files: skill file occurrences and content hashes
  repos/       # 1 Parquet file: repository metadata, including owners
```

Download or verify them (needs Python 3, curl, and internet access):

```sh
python3 scripts/download_data.py
```

The script fetches four files at a time, resumes partial downloads, and checks
each size and SHA-256 hash against `download_manifest.json`. A changed upstream
file fails the check.

[relationships.md](relationships.md) covers the fields and join;
[schema_report.json](schema_report.json) has the full schemas and counts.

## RQ1 table
`scripts/build_reuse_table.py` writes `processed/rq1_skill_repository_owners.parquet`
(kept out of Git): one row per distinct content–repository pair, with string
columns `content_hash`, `repository_id`, and `owner_id`. Every occurrence counts,
including non-representative copies; repeated paths in one repository collapse
to one row.

The build checks identifiers, join counts, uniqueness, and source coverage, then
writes `processed/validation.json` and the first 20 rows to
`processed/preview.csv`. Cleaning decisions are in
[processed/README.md](processed/README.md).

```python
import duckdb

duckdb.read_parquet('data/processed/rq1_skill_repository_owners.parquet').limit(10).show()
```

## Reuse prevalence
`scripts/analyze_reuse_prevalence.py` reads the RQ1 table, or else the legacy
`processed/skill_repositories.parquet` or `cleaned/skill_repositories.csv`, and
writes to `analysis/`:

- `reuse_summary.csv`: metrics, input scope, and validation counts.
- `reuse_by_content.csv`: repository and known-owner counts per content, for
  joining features on `content_hash`. Kept out of Git.
- `reuse_distribution.png`: repository and known-owner distributions on a log
  frequency axis.

A content is reused when it appears in at least two repositories; the
denominator is all contents. Quantiles use linear interpolation, and `n_rows`
counts input rows before deduplication. Missing identifiers or conflicting
owners stop the script; missing owners are left out of owner counts and
reported. Scope is `full` only when `processed/reproduction.json`, the record of
a checksum-verified rebuild from commit `4fa1924`, matches the input.

Hashes match byte-identical main files only, so edited copies and bundled
resources are missed. Repository counts do not identify authors. The input
keeps forks and files with invalid front matter.

## Concentration and qualitative analysis
See [analysis/concentration.md](analysis/concentration.md) and
[analysis/qualitative_analysis.md](analysis/qualitative_analysis.md).

## RQ2 description analysis
Member 1's script extracts description word and character counts and estimated
Flesch Reading Ease, then compares them with repository and owner reuse counts:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_descriptions.py
```

The complete feature table is
`processed/rq2_description_features.parquet`, with one row per `content_hash`
and the same content coverage as RQ1. Large Parquet files remain outside Git.
The script writes two charts, grouped statistics, correlations, a summary, and
a 20-row feature preview to `analysis/`. Methods, findings, and presentation
notes are in [analysis/description_analysis.md](analysis/description_analysis.md).

## RQ2 skill structure analysis
Member 2's `scripts/analyze_structure.py` requires all 31 raw artifacts shards,
the existing `analysis/reuse_by_content.csv`, and
`processed/rq1_skill_repository_owners.parquet`. The last file is checked for
changes, not used to recalculate Q1. Install `requirements.txt`, then run:

```sh
.venv/bin/python scripts/analyze_structure.py
```

The full content-level handoff is `processed/rq2_structure_features.parquet`
(ignored by Git). Small `analysis/structure_*` tables, figures, summary and audit
records accompany [analysis/structure_analysis.md](analysis/structure_analysis.md),
which includes input acquisition and reproduction steps, a typed feature
dictionary with NULL counts, join instructions, results and final-report text.
Main resource comparisons exclude missing flags and truncated compositions;
missing flags are never treated as absence. Including truncated compositions
reverses the scripts prevalence contrast, so report the sensitivity results.

## RQ2 repository characteristics
Member 3's script joins the RQ1 table to repository metadata and aggregates
stars, primary language, and repository age across every repository holding a
content:

```sh
.venv/bin/python scripts/analyze_repositories.py
```

The complete feature table is
`processed/rq2_repository_features.parquet`, one row per `content_hash` with
the same content coverage as RQ1. The script writes three charts, star and age
bin statistics, per-language statistics, correlations, a summary, an audit, and
a 20-row preview to `analysis/`.

Because a reused content sits in many repositories and the data cannot say
which one created it, median stars and median age are the primary aggregates
and the maxima are reported only as a sensitivity check: a maximum rises with
repository count by construction. Repository age uses a fixed reference date
taken from the data, not the run date. Methods, findings, and limitations are
in [analysis/repository_analysis.md](analysis/repository_analysis.md).

## RQ2 statistical modelling
Member 4's script combines the three RQ2 feature tables, reports Spearman
correlations, and fits negative binomial regressions:

```sh
.venv/bin/python scripts/model_reuse.py
```

It builds nothing itself. Run `analyze_descriptions.py`, `analyze_structure.py`,
and `analyze_repositories.py` first; the script names the missing producer and
stops if a table is absent, and it re-hashes all three afterwards to prove it
left them untouched.

The outcome is `repo_count - 1`, the extra repositories beyond the first,
because `repo_count` has no zeros and a count model on it would be
misspecified. Continuous predictors are `log1p`-transformed and standardized,
so each coefficient reads as an incidence rate ratio per standard deviation and
the terms are comparable. The dispersion is found by profile likelihood over a
golden-section search, since joint maximum likelihood collapses to the Poisson
boundary on this data. Because repository features are aggregated over the same
repositories that define the outcome, a skill-features-only model is fitted
alongside the full one. Results, robustness checks, and limitations are in
[analysis/modeling_analysis.md](analysis/modeling_analysis.md).

The script also writes the joined table it fits,
`processed/rq2_combined_features.parquet` (ignored by Git), with every
description, structure, and repository feature on one row per content and an
`in_model_sample` flag. Use it instead of repeating the three-way join; its
hash is recorded in `analysis/modeling_audit.json`.

Focused measurement checks can be run with:

```sh
.venv/bin/python -m unittest discover -s tests -v
```
