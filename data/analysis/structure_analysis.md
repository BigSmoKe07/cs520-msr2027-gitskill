# RQ2: Skill structure and reuse

## Findings

This analysis uses the full checksum-verified artifacts snapshot: 3,797,117
occurrences and 1,877,981 unique contents. It reuses the existing Q1
`reuse_by_content.csv` without recomputing or modifying it.

### Experiment 1: body length

All 1,877,981 representatives have nonnegative `body_chars`; no records are
excluded. Body length and repository count have a weak positive Spearman
association (rho = 0.04581, average ranks for ties). The binned relationship
is not monotonic; longer text should not be described as uniformly more reused.

| Body characters (lower inclusive, upper exclusive) | Contents | Mean repositories | Reused in 2+ repositories |
| --- | ---: | ---: | ---: |
| 0–<500 | 90,377 | 1.4414 | 10.66% |
| 500–<1,000 | 115,631 | 1.4304 | 13.87% |
| 1,000–<2,500 | 342,063 | 1.5235 | 13.90% |
| 2,500–<5,000 | 449,463 | 1.5441 | 18.22% |
| 5,000–<10,000 | 498,769 | 1.7589 | 16.00% |
| 10,000–<20,000 | 284,267 | 1.9839 | 18.66% |
| 20,000+ | 97,411 | 1.7973 | 18.58% |

Median repository count is 1 in every interval. Fixed intervals were selected
for readable character-length comparisons, not fitted to maximize differences.

### Experiments 2 and 3: resource comparisons

Both main comparisons use the same 1,624,187 contents: both resource flags
must be nonmissing and `composition_truncated=0`. Exclusions total 253,794:
1,544 missing-resource contents and 252,250 known-resource, truncated contents.
No known-resource rows have unknown truncation status in this snapshot.

| Representative resources | Contents | Mean repositories | Median | Reused in 2+ repositories |
| --- | ---: | ---: | ---: | ---: |
| Without scripts | 1,423,937 | 1.6881 | 1 | 14.60% |
| With scripts | 200,250 | 1.8151 | 1 | 15.36% |
| Without references | 1,170,360 | 1.6402 | 1 | 13.88% |
| With references | 453,827 | 1.8675 | 1 | 16.79% |

The main script comparison has a +0.762 percentage-point reuse difference
and +0.1270 mean-repository difference. References have a +2.918
percentage-point reuse difference and +0.2273 mean-repository difference.
These are descriptive, unadjusted associations, not causal effects or formal
claims of statistical significance. Full statistics include P95, P99, maxima,
and reused-content counts in the CSVs.

### Sensitivity analyses

Conflict means that at least two **observed non-null** occurrence flags disagree
for the same content hash. Missing flags are not treated as disagreements.
We find 57 script-conflict contents and 111 reference-conflict contents, with
131 in their union. All conflict-exclusion scopes remove that union from both
comparisons, keeping the sample definition identical between experiments.
Many nonrepresentative occurrences lack resource enrichment, so these are
known conflicts, not an exhaustive inventory of inconsistent bundles.

| Scope | Included | Excluded from all contents | Scripts prevalence difference (pp) | References prevalence difference (pp) |
| --- | ---: | ---: | ---: | ---: |
| Main: untruncated, known resources | 1,624,187 | 253,794 | +0.762 | +2.918 |
| Include truncated, known resources | 1,876,437 | 1,544 | −0.576 | +0.550 |
| Untruncated, exclude known conflicts | 1,624,084 | 253,897 | +0.755 | +2.908 |
| Include truncated, exclude known conflicts | 1,876,306 | 1,675 | −0.583 | +0.540 |

Differences are **with minus without** the specified resource. Of the 131
known-conflict contents, 103 belong to the main eligible sample. Removing
known conflicts changes the differences by less than 0.01 percentage points
in all comparisons. In contrast, including truncated compositions reverses
the scripts prevalence difference and substantially reduces the references
difference. Both resource comparisons retain a positive mean-repository
difference in all scopes; prevalence and mean count measure different aspects
of the skewed reuse distribution and must not be conflated.

## Data processing and consistency with Member 1

- Read `data/raw/artifacts/*.parquet`; require exactly the manifest's 31 files
  and verify every file size and SHA-256 hash.
- Select `dedup_primary=1`, alias `file_sha AS content_hash`, and require exactly
  one representative for every content. Representatives are not assumed to
  identify original authors or original repositories.
- Join existing `data/analysis/reuse_by_content.csv` on `content_hash`; require
  unique keys and exact content coverage in both directions. Repository counts
  include all repositories from Q1, not just the representative repository.
- Keep every content in the feature export, including singletons, missing
  resources, truncated compositions, and conflicting copies. Analysis scopes
  are applied only when computing comparison statistics.
- Use the source-provided `body_chars`; do not substitute whole-file size or
  recalculate a potentially different Markdown-body definition. Flags remain
  numeric 0/1/NULL, and missing flags are never filled with zero. Unknown
  truncation status is excluded from both resource comparison scopes.
- As in Member 1's main analysis, do not filter forks or front-matter validity.
  Body analysis retains all valid body lengths regardless of composition status.
- Resource flags describe the representative bundle. Conflict flags use all
  observed occurrences, without turning representative resource measurements
  into an any-copy aggregation. The latter would define a different exposure.

## Reproduction and artifacts

Run from the project root. Python 3.11 was used for this analysis. Install the
repository's pinned dependencies; the structure script uses DuckDB and
Matplotlib, plus NumPy and Pillow installed with Matplotlib. Curl and network
access are needed only when downloading source files.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Three inputs must be present before running the structure script:

| Input | Required contents and purpose | How to obtain it |
| --- | --- | --- |
| `data/raw/artifacts/*.parquet` | All 31 manifest-listed shards; 6,449,224,347 bytes; structure and representative records | Download from `mvaccargiu/gitskills` using the existing downloader below |
| `data/analysis/reuse_by_content.csv` | 1,877,981 unique hashes with `repo_count` and `owner_count` | Reuse the existing Q1 Task 2 export or request the full CSV from its author |
| `data/processed/rq1_skill_repository_owners.parquet` | 3,127,142 content–repository pairs | Reuse the Task 1 export or request it from its author; the structure script reads its hash to verify that it stays unchanged |

All three inputs are excluded from Git. A fresh clone does not contain them;
the committed feature preview is not a substitute. If both Q1 exports are
available, download only artifacts by calling the unchanged downloader with
the manifest filtered to that table:

```sh
.venv/bin/python -B - <<'PY'
import json
import runpy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

module = runpy.run_path('scripts/download_data.py')
manifest = json.loads(Path('data/download_manifest.json').read_text())
download = module['download']
download.__globals__['MANIFEST'] = manifest
files = [f for f in manifest['files'] if f['path'].startswith('data/artifacts/')]
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(download, files))
PY
```

This saves files under `data/raw/artifacts/`, resumes partial downloads, and
verifies sizes and SHA-256 hashes. No dataset token is configured by the script.
The manifest uses upstream revision `main`; changed files fail the fixed
checksum checks rather than silently changing the analysis population.

If the Q1 exports cannot be obtained, reproduce those prerequisites separately
using the existing pipeline (artifacts and repos total 6.47 GB):

```sh
.venv/bin/python scripts/download_data.py
.venv/bin/python scripts/build_reuse_table.py
.venv/bin/python scripts/analyze_reuse_prevalence.py
```

Run these only to create missing prerequisites; the Q1 analysis also rewrites
its own summary and figure. They were not rerun for this structure analysis.
See [../processed/README.md](../processed/README.md) for cleaning details.

With the three inputs available, generate the **complete** feature Parquet,
statistics, figures and audit records, then run the focused tests:

```sh
.venv/bin/python scripts/analyze_structure.py
.venv/bin/python -B -m unittest discover -s tests -p test_structure_analysis.py -v
```

The script performs no download and does not run Q1 or Member 1's analysis.
It verifies source hashes on each full run. The feature Parquet is ignored by
Git, as are raw data, any DuckDB spill files under `data/raw/`, plotting cache
under `.venv/`, and the existing large Q1 CSV. Rerunning replaces only this
analysis's outputs; it never deletes input files.

| File | Purpose |
| --- | --- |
| `data/processed/rq2_structure_features.parquet` | All 1,877,981 contents; primary handoff to the combined-modeling teammate |
| `structure_features_preview.csv` | First 20 contents; inspection only |
| `structure_body_groups.csv` | Body intervals and count/prevalence summaries |
| `structure_correlations.csv` | Body Spearman coefficient and sample size |
| `structure_resource_groups.csv` | Scripts/references group statistics in all four scopes |
| `structure_scopes.csv` | Included/excluded counts and exclusion categories |
| `structure_sensitivity.csv` | With-minus-without prevalence and mean differences, and prevalence ratios |
| `structure_summary.json` | Overall sample, missingness, conflict counts and correlation |
| `structure_audit.json` | Checksums, validation, raw missingness, composition status and plotted values |
| `structure_body_reuse.png` | Body-length prevalence and mean repository count |
| `structure_scripts_reuse.png` | Main script comparison |
| `structure_references_reuse.png` | Main reference comparison |

Paths in the table without a directory prefix are under `data/analysis/`.
The Parquet must be shared separately or regenerated locally; Git contains the
script and small results.

## Feature dictionary and handoff

The full feature table has 1,877,981 rows, one per `content_hash`. The source
[GitSkills schema](https://github.com/giuseppedestefanis/gitskills-sample#schema)
defines the original hash, parsed body length, folder summaries and collection
flags; the [full dataset card](https://huggingface.co/datasets/mvaccargiu/gitskills)
provides the Parquet schema. Counts and conflict indicators below are our
derived fields. Types and NULL counts are from the exported full Parquet.

| Field | Parquet/DuckDB type | Meaning | NULL rows |
| --- | --- | --- | ---: |
| `content_hash` | `VARCHAR` | Source `file_sha`: Git blob hash identifying exact main-file content; unique join key | 0 |
| `repo_count` | `BIGINT` | Distinct repositories containing the content, from the existing Q1 CSV | 0 |
| `owner_count` | `BIGINT` | Distinct known repository-owner accounts, from the existing Q1 CSV; not authors | 0 |
| `body_chars` | `BIGINT` | Source-provided parsed body length in characters on the representative | 0 |
| `has_scripts` | `BIGINT` | Source representative folder-summary flag: 1 indicates scripts, 0 indicates no scripts recorded; NULL is unknown | 1,544 |
| `has_references` | `BIGINT` | Source representative folder-summary flag: 1 indicates reference material, 0 indicates none recorded; NULL is unknown | 1,544 |
| `composition_truncated` | `BIGINT` | Source directory-listing bookkeeping: 1 flags a folder above the listing cap; 0 is not flagged truncated; NULL is unknown | 1,544 |
| `composition_fetched` | `BIGINT` | Source composition-retrieval bookkeeping flag: 1 is marked fetched; 0 is not marked fetched | 0 |
| `scripts_conflict` | `BOOLEAN` | True if observed non-NULL script flags disagree across occurrences of this hash | 0 |
| `references_conflict` | `BOOLEAN` | True if observed non-NULL reference flags disagree across occurrences of this hash | 0 |
| `any_resource_conflict` | `BOOLEAN` | Logical OR of the two conflict flags | 0 |
| `resources_known` | `BOOLEAN` | Both representative resource flags are non-NULL; not a completeness guarantee | 0 |

In this export, `composition_fetched=1` for 1,876,437 contents and 0 for 1,544.
The latter are the same rows with NULL resource and truncation flags.
`composition_truncated=0` for 1,624,187 contents and 1 for 252,250.
A fetched composition can still be truncated: the flags must not be combined
into a single success indicator. Upstream documentation does not specify the
numeric listing cap or detailed retrieval error codes; we do not infer them.
Resource absence on a truncated listing is not reliable evidence of true
absence. A false conflict flag means no disagreement was observed, not that
every copy's resources were inspected.

For the combined RQ2 analysis, join on `content_hash`, never on the
representative repository or row position. Check unique hashes in both tables
and equal content coverage before joining; verify that row count and distinct
hash count remain 1,877,981 afterwards. For example, after those checks:

```sql
SELECT s.*, d.* EXCLUDE (content_hash, repo_count, owner_count)
FROM read_parquet('data/processed/rq2_structure_features.parquet') AS s
JOIN read_parquet('data/processed/rq2_description_features.parquet') AS d
USING (content_hash);
```

Retain only one copy of the Q1 outcome columns, verify their agreement, and
preserve NULLs when loading into pandas or a modeling tool. Keep the full
feature table; apply scope filters in the combined analysis. To reproduce our
main resource sample, use `resources_known AND composition_truncated=0`.
For the known-conflict sensitivity sample, also require
`NOT any_resource_conflict`. Other feature missingness may further reduce a
model's sample and must be reported separately.

## Validation

The analysis checks source integrity, representative uniqueness, bidirectional
content coverage, join cardinality, allowed flag values, nonnegative lengths,
reuse-count bounds and full Parquet round-trip equality. It verifies that all
body bins partition the valid sample and that resource groups cover each scope.
Plots read the delivered CSVs; audit records their plotted values and image
dimensions. SHA-256 checks confirm that the existing Q1 CSV and cleaned Parquet
remain unchanged. Focused synthetic tests distinguish missing, unknown,
truncated and conflicting observations and check interval boundaries.
An independent NumPy calculation over the saved full feature table verifies
all seven statistics for each of the 23 body/resource groups and recomputes
the full-sample tied-rank Spearman coefficient. No modeling package or new
dependency was added; NumPy and Pillow are already installed through Matplotlib.

## Final report text

### Methodology

We examined skill structure using the complete GitSkills artifacts snapshot
(3,797,117 occurrences). Following the description analysis, we selected one
`dedup_primary=1` representative per exact-file hash and joined the existing
repository and owner reuse counts, yielding 1,877,981 unique contents. We
measured body length using the provided character count and characterized
bundled scripts and references using representative resource flags. Body
analysis included all valid lengths and used fixed length intervals and
Spearman correlation with average ranks for ties. Main resource comparisons
required both resource flags to be observed and composition enumeration to be
untruncated (n=1,624,187). We compared sample sizes, mean and median repository
counts, upper quantiles, and the proportion appearing in at least two
repositories. Sensitivity analyses included truncated compositions and removed
contents with observed cross-copy resource conflicts. Missing flags were not
imputed. Multivariable modeling is left to the combined analysis.

### Results

Body length had a weak positive association with repository count
(Spearman rho=0.0458), with nonmonotonic differences between length intervals.
In the main sample, contents with scripts had a reuse prevalence of 15.36%
versus 14.60% without scripts, while contents with references had a prevalence
of 16.79% versus 13.88% without references. Mean repository counts were 1.815
versus 1.688 for scripts and 1.868 versus 1.640 for references; group medians
were 1. Including truncated compositions reversed the scripts prevalence
difference (+0.762 to −0.576 percentage points) and reduced the references
difference (+2.918 to +0.550 percentage points). Removing known resource
conflicts changed differences by less than 0.01 percentage points. Thus,
resource associations, particularly scripts prevalence, depended on the
composition-completeness restriction.

### Limitations

Hashes identify byte-identical main files rather than complete bundles or
edited copies. Resource properties are measured on a representative copy and
may differ across holders; we observed 131 contents with conflicting resource
flags, but sparse enrichment on other occurrences limits conflict detection.
There were 1,544 representatives with missing resource flags and 252,250 with
truncated composition enumeration. Truncation may hide resources, while
excluding such records may select a different population; observed sensitivity
does not establish which estimate is unbiased. Forks and invalid front matter
remain in the main population. Repository counts are skewed, do not identify
original authors, and may reflect repository or other skill characteristics.
Results are unadjusted associations and do not establish causation.
