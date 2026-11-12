# GitSkills data

## Reuse prevalence analysis

Run `.venv/bin/python scripts/analyze_reuse_prevalence.py` after installing
`requirements.txt`. Matplotlib is required for the PNG; DuckDB performs aggregation.
The script prefers `processed/rq1_skill_repository_owners.parquet`, then the
legacy `processed/skill_repositories.parquet`, then `cleaned/skill_repositories.csv`.
It never combines or changes input files.

The locally reproduced full input was generated using the unchanged scripts from
`origin/data-creation_clean` at commit `4fa1924`: download 32 source files using
`download_data.py`, then run `build_reuse_table.py` in that checkout. All manifest
sizes and SHA-256 checks passed. `processed/reproduction.json` records the build
checks without replacing the existing Task 1 validation report. Raw data is not
required to rerun this analysis once the cleaned Parquet has been saved.

Three outputs are written under `data/analysis/`:

- `reuse_summary.csv`: metric/value table, input scope, and validation counts.
- `reuse_by_content.csv`: all contents, ordered by hash, with distinct repository
  and known-owner counts. Teammates can join features on `content_hash`.
- `reuse_distribution.png`: repository and known-owner distributions, with
  explicit count ranges and a logarithmic frequency axis.

Reuse means presence in at least two distinct repositories. The prevalence
denominator is all distinct contents, including singletons. Quantiles use
continuous linear interpolation. Input `n_rows` is measured before deduplication;
duplicate metrics count excess rows. Missing/blank required identifiers and
conflicting owner mappings stop analysis. Missing owners are excluded from owner
counts and affected contents are reported. One known owner does not prove all
copies belong to that owner. Scope defaults to unknown without matching local
reproduction provenance.

The input retains forks and files irrespective of front-matter validity. Hashes
detect byte-identical main files, not edited copies or identical bundled resources;
repository counts do not identify original authors. No concentration analysis is
performed. The large content CSV is a local sharing artifact, excluded from Git;
it can be regenerated with the command above.

Source: https://huggingface.co/datasets/mvaccargiu/gitskills

Paper: https://arxiv.org/abs/2608.10906

The RQ1 input tables are stored locally as:

```text
data/raw/
  artifacts/   # 31 Parquet files: skill file occurrences and content hashes
  repos/       # 1 Parquet file: repository metadata, including owners
```

The download totals 6,468,877,464 bytes (about 6.47 GB). Raw data is excluded
from Git. The other dataset tables are not needed for RQ1 task one.

To download or verify the files, run from the project root:

```sh
python3 scripts/download_data.py
```

Requires Python 3, curl, and internet access. The script downloads four files
at a time, resumes partial downloads, and checks file sizes and SHA-256 hashes
against `download_manifest.json`. The manifest records the source files and
expected hashes retrieved from Hugging Face. If the upstream files change,
checksum validation will fail rather than silently accepting different data.

These are raw source tables; cleaning and deduplication are a separate step.

See [relationships.md](relationships.md) for the verified RQ1 fields, join,
and cleaning implications. [schema_report.json](schema_report.json) records
the complete inspected schemas and validation counts.

## RQ1 skill content, repository, and owner table

Run `.venv/bin/python scripts/build_reuse_table.py` to create
`data/processed/rq1_skill_repository_owners.parquet` with three string columns:
`content_hash`, `repository_id`, and `owner_id`. Each row represents one
distinct content–repository pair. Repository and owner IDs are the names from
the source snapshot. All source occurrences contribute, including copies that
are not representatives; multiple paths with the same content in one repository
are collapsed. The raw Parquet files retain all original file occurrences.

The build checks identifiers, join row counts, uniqueness, and complete coverage
of source combinations against the saved output. Results are recorded in
`processed/validation.json`; `processed/preview.csv` shows the first 20 rows.
The generated Parquet table is excluded from Git and can be rebuilt locally.
See [processed/README.md](processed/README.md) for cleaning decisions and
reproduction instructions.

To query it in Python:

```python
import duckdb

table = duckdb.read_parquet('data/processed/rq1_skill_repository_owners.parquet')
table.limit(10).show()
```
