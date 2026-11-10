# Cleaned RQ1 dataset

This table supports RQ1 by linking identical skill contents to repositories and
their owners. It can also supply reuse counts for RQ2, but is not a complete
RQ2 feature dataset. RQ2 additionally needs description and body properties,
bundled-resource features, and repository characteristics such as stars,
language, and age. The downloaded raw tables contain additional source fields
that can be used to construct those features.

`rq1_skill_repository_owners.parquet` contains three string columns:

| Column | Source | Meaning |
| --- | --- | --- |
| content_hash | artifacts.file_sha | Exact skill file content hash |
| repository_id | artifacts.repo_full_name | Repository full name |
| owner_id | repos.owner | Repository owner account name |

Each row is one distinct content–repository pair. Names serve as identifiers
within the dataset snapshot; they are not numeric GitHub IDs.

## Cleaning decisions

- Join all artifact occurrences to repository metadata using
  `artifacts.repo_full_name = repos.full_name`. Check repository key uniqueness
  and unmatched occurrences before proceeding; use a left join and verify that
  its row count equals the original occurrence count.
- Require non-null, nonblank hashes, repository names, and owners. Require hashes
  to contain exactly 40 lowercase hexadecimal characters. No such invalid rows
  were found. If these checks fail on future input, the script stops for review
  rather than silently dropping records or guessing identifiers.
- Collapse repeated copies of the same content within one repository with
  `SELECT DISTINCT content_hash, repository_id, owner_id`. Keep the same hash
  in every different repository where it appears. Check that each content and
  repository pair has only one owner in the saved output.
- Preserve source identifier spelling; do not normalize skill text or recompute
  hashes. Include nonrepresentative occurrences. Missing enriched text is not
  grounds for deleting a copy.
- Do not exclude files based on front-matter validity, filename case, fork status,
  or enrichment flags in this foundational table. Such exclusions change the
  analysis population and can be applied explicitly in later sensitivity checks.
  Identifier validation does not establish whether a file is a valid agent skill.

The raw source tables remain available with paths and all file occurrences.
Use those when measuring file occurrences; this cleaned table measures
content presence in repositories.

## Validation and export

The script reopens the compressed Parquet export, checks uniqueness, and compares
the saved combinations with the source join in both directions using `EXCEPT`.
This verifies that deduplication neither loses cross-repository copies nor adds
unexpected combinations. Exact results are saved in `validation.json`.

The full input has 3,797,117 file occurrences. The output has 3,127,142 rows,
representing 1,877,981 distinct contents, 282,200 repositories, and 195,841 owner
accounts. Deduplication collapses 669,975 additional file occurrences within
content–repository pairs. No invalid identifiers, unmatched occurrences,
duplicate output pairs, missing combinations, or extra combinations were found.

`preview.csv` contains only the first 20 rows for inspection, not the full data.
Generated Parquet files are excluded from Git.

## Rebuild

With the raw data downloaded, run from the project root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_reuse_table.py
```

The build script is `scripts/build_reuse_table.py` and dependencies are pinned
in `requirements.txt`.
