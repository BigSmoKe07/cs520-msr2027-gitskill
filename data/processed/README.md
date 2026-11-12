# RQ1 table

`rq1_skill_repository_owners.parquet` links identical skill contents to
repositories and owners. It also gives RQ2 its reuse counts; RQ2's features
(description, body, bundled files, stars, language, age) come from the raw
tables.

| Column | Source | Meaning |
| --- | --- | --- |
| content_hash | artifacts.file_sha | Exact skill file content hash |
| repository_id | artifacts.repo_full_name | Repository full name |
| owner_id | repos.owner | Repository owner account name |

Each row is one distinct content–repository pair. IDs are names from the
snapshot, not numeric GitHub IDs.

## Cleaning decisions

- Left-join every artifact occurrence to `repos` on
  `artifacts.repo_full_name = repos.full_name`, after checking that repository
  keys are unique and every occurrence matches. The join must keep the
  occurrence count.
- Require nonblank hashes, repository names, and owners, and hashes of exactly
  40 lowercase hex characters. None failed; if future input fails, the script
  stops instead of dropping rows or guessing identifiers.
- Collapse copies within one repository with
  `SELECT DISTINCT content_hash, repository_id, owner_id`, keeping the hash in
  every other repository. Each content–repository pair must have one owner.
- Keep identifiers as spelled; do not normalize skill text or recompute hashes.
  Keep non-representative occurrences, even without enriched text.
- Keep files regardless of front-matter validity, filename case, fork status,
  or enrichment flags. Those filters change the population and belong in
  sensitivity checks. A valid identifier does not make a file a valid skill.

This table measures presence in repositories. For file-occurrence counts, use
the raw tables.

## Validation

The script rereads the saved Parquet file, checks uniqueness, and compares it
with the source join in both directions using `EXCEPT`, so deduplication can
neither drop nor add combinations. Results are in `validation.json`.

The input has 3,797,117 file occurrences. The output has 3,127,142 rows
covering 1,877,981 distinct contents, 282,200 repositories, and 195,841 owners,
after collapsing 669,975 within-repository copies. No invalid identifiers,
unmatched occurrences, duplicate pairs, or missing or extra combinations were
found. `preview.csv` holds the first 20 rows; Parquet files stay out of Git.

## Rebuild

With the raw data downloaded:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_reuse_table.py
```
