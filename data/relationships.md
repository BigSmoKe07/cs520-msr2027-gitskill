# RQ1 fields and relationships

`scripts/inspect_schema.py` checked these against all downloaded Parquet files.
`schema_report.json` has every column, type, and count.

## Fields

| Table | Field | Type | Meaning |
| --- | --- | --- | --- |
| artifacts | file_sha | VARCHAR | Content hash; identical bytes share a hash |
| artifacts | repo_full_name | VARCHAR | Repository containing this file |
| artifacts | path | VARCHAR | File path within that repository |
| repos | full_name | VARCHAR | Unique repository name; matches repo_full_name |
| repos | owner | VARCHAR | Repository owner's account name |

There are no numeric repository or owner IDs, so repository full names and owner
account names are the identifiers. An owner can have many repositories, a
repository many skill files, and one hash can appear at several paths and in
several repositories.

## Join

```sql
SELECT
    a.file_sha AS content_hash,
    a.repo_full_name AS repository_id,
    r.owner AS owner_id,
    a.path
FROM read_parquet('data/raw/artifacts/*.parquet') AS a
LEFT JOIN read_parquet('data/raw/repos/*.parquet') AS r
    ON a.repo_full_name = r.full_name;
```

Run it from the project root with DuckDB. `repository_id` and `owner_id` are
aliases for string names. The left join keeps occurrences that lack metadata;
the current data has none.

## Full-data checks

| Check | Result |
| --- | ---: |
| File occurrences | 3,797,117 |
| Distinct contents | 1,877,981 |
| Repositories | 282,200 |
| Distinct owner accounts | 195,841 |
| Missing hashes, artifact repositories, or paths | 0 |
| Hashes not matching 40 lowercase hexadecimal characters | 0 |
| Missing repository names or owners | 0 |
| Duplicate repository names in repos | 0 |
| Duplicate repository–path rows in artifacts | 0 |
| Artifact rows without a matching repository | 0 |
| Rows after the left join | 3,797,117 |
| Joined rows missing an owner | 0 |
| Distinct content–repository pairs | 3,127,142 |
| Extra occurrences within content–repository pairs | 669,975 |

## Cleaning implications

- Keep the occurrence table, with `path`, for file-occurrence counts.
- For repository-based reuse, keep one row per distinct
  `content_hash, repository_id, owner_id`. Several paths with one hash in a
  repository count once, and the hash stays in every repository.
- Do not filter to `dedup_primary = 1`: it keeps one representative per content
  and drops the copies that measure reuse. Missing enriched text on the other
  rows is no reason to drop them.
- `owner` is the repository owner, not the skill's author. The join cannot tell
  which repository created a skill.

## Reproduce the inspection

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/inspect_schema.py
```

It writes the schema report only and builds no tables.
