# RQ1 fields and relationships

These findings were checked against all downloaded Parquet files with
`scripts/inspect_schema.py`. Full column names, types, and validation counts
are recorded in `schema_report.json`.

## Fields to use

| Table | Field | Type | Meaning |
| --- | --- | --- | --- |
| artifacts | file_sha | VARCHAR | Content hash; identical bytes share a hash |
| artifacts | repo_full_name | VARCHAR | Repository containing this file |
| artifacts | path | VARCHAR | File path within that repository |
| repos | full_name | VARCHAR | Unique repository name; matches repo_full_name |
| repos | owner | VARCHAR | Repository owner's account name |

The tables do not contain numeric repository IDs or owner IDs. Use repository
full names and owner account names as identifiers within this dataset snapshot.
An owner can have many repositories; a repository can contain many skill files;
the same content hash can occur at multiple paths and in multiple repositories.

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

Run from the project root using DuckDB. The aliases `repository_id` and
`owner_id` are readable names for string identifiers, not numeric source IDs.
The left join preserves occurrences if metadata is missing; the current data
has no unmatched repositories or missing owners.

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

## Implications for cleaning

Preserve the occurrence table, including `path`, for file occurrence counts.
For repository-based reuse, derive a second table with one row per distinct
`content_hash, repository_id, owner_id` combination. Multiple paths containing
the same hash in one repository count as one repository for that content.
Keep the same content hash across different repositories.

Do not filter to `dedup_primary = 1` for reuse analysis: that selects a single
representative per content and would discard the other occurrences needed to
measure reuse. Missing enriched text on nonrepresentative rows does not mean
the occurrence should be removed.

`owner` identifies the repository owner, not the skill's author or original
creator. This join cannot identify which repository first created the skill.

## Reproduce the inspection

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/inspect_schema.py
```

The inspection writes the schema report but does not create cleaned tables.
