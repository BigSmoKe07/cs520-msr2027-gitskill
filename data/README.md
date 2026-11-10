# GitSkills data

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
