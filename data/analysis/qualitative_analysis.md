# RQ1 qualitative analysis of highly reused skills

This analysis inspects highly reused skill contents to find out what kinds of
skills are copied across repositories, such as official examples, templates,
and catalog entries. Reuse counts come from the Task 1 table
`data/processed/rq1_skill_repository_owners.parquet`; evidence comes from the
raw `artifacts` and `repos` tables.

## Run

With the raw data downloaded and the Task 1 table built, run from the project
root:

```sh
.venv/bin/python scripts/classify_reused_skills.py
```

Files in `data/analysis/`:

- `qualitative_codes.csv` (input): the hand-assigned code for each sampled
  content: hash, name, category, source repository, and rationale.
- `qualitative_classification.csv`: the classification table, one row per
  sampled content with its evidence and codes.
- `qualitative_summary.csv`: contents, repository occurrences, and catalog
  entries per stratum and category.

The script stops unless every sampled content has exactly one code, with a known
category, a rationale, and a name that matches the data. To code a new sample,
start from a header-only `qualitative_codes.csv`: the script writes the evidence
for uncoded rows to the classification table, then stops.

## Sample

Contents are ranked by repository count, with ties broken by owner count and
then hash. The sample has two strata of 50 contents each:

- **head**: the 50 most-reused contents (ranks 1–50, 250–951 repositories each).
- **top1pct_sample**: 50 contents from the rest of the top 1% (ranks
  51–18,780), taken as the first 50 by content hash. Hashes are unrelated to
  reuse, so this is a reproducible random sample. It covers ranks 2,130–18,408
  (13–60 repositories each).

## Evidence columns

| Column | Meaning |
| --- | --- |
| `repo_count`, `owner_count` | Distinct repositories and owners containing the content |
| `catalog_share` | Share of those repositories holding at least 100 distinct skill contents. These catalog-like repositories are about the top 1% of repositories by skill count. |
| `spread` | `catalog` if `catalog_share` is at least 0.5, otherwise `projects` |
| `vendored_share` | Share of repositories where the file sits under `site-packages/` or `node_modules/` |
| `body_chars`, `has_scripts`, `has_references`, `description` | From the content's representative row in `artifacts` |
| `common_path` | Most frequent file path |
| `most_starred_repo`, `most_starred_repo_stars` | Most-starred repository containing the content; not necessarily its origin |
| `source_evidence` | Whether the coded source repository holds this exact content (`exact_copy`), another skill with the same name (`same_name`), neither (`not_found`), or is missing from the snapshot (`not_in_snapshot`) |
| `sibling_share` | Share of the content's repositories that also hold another sampled content coded with the same `source`; blank when no source is coded |

## Codebook

Each content gets one category describing who published it and why it is
copied. The first matching row applies.

| Category | Definition |
| --- | --- |
| `template_or_placeholder` | No task-specific instructions: skill-authoring templates and placeholder files, such as Git symbolic links stored as path text. |
| `official_example` | Published by an AI coding-agent vendor, such as Anthropic or Cursor, as an example or reference skill for its own agent. |
| `vendor_guidance` | Published by the maintainer of a technology (library, framework, or service) to guide agents that use it, such as Vercel, Supabase, FastAPI, Neon, Microsoft, Zoom, PixiJS, or Composio. |
| `framework_bundle` | Shipped inside an agent framework or AI development method and copied with it: installers write it into projects (BMAD, GSD), or users re-upload the framework's repository (Hermes Agent, Paperclip). |
| `project_specific` | Written for one ordinary software project, organization, or course. Copies come from clones of that project, course work, or one owner's repositories. |
| `community_collection` | Part of a third-party skill library, plugin, or collection maintained by individuals or communities. |

Catalogs redistribute skills of every category, so catalog entries are measured
by `spread` rather than coded as a category: a content is a **catalog entry**
when at least half of its repositories are catalog-like.

`source` names the publishing repository or collection when the evidence
identifies it: the skill's own text (front-matter author, license, or source
fields; references to sibling skills), an exact or same-name copy in the
snapshot, or co-occurrence with sibling skills. Otherwise it is blank.

## Results

| Stratum | Category | Contents | Repository occurrences | Share of stratum occurrences | Catalog entries |
| --- | --- | ---: | ---: | ---: | ---: |
| head | official_example | 20 | 10,100 | 47.4% | 0 |
| head | community_collection | 21 | 8,046 | 37.8% | 0 |
| head | vendor_guidance | 8 | 2,763 | 13.0% | 0 |
| head | template_or_placeholder | 1 | 398 | 1.9% | 0 |
| top1pct_sample | community_collection | 29 | 911 | 61.3% | 21 |
| top1pct_sample | vendor_guidance | 10 | 359 | 24.2% | 6 |
| top1pct_sample | framework_bundle | 5 | 117 | 7.9% | 2 |
| top1pct_sample | project_specific | 3 | 56 | 3.8% | 0 |
| top1pct_sample | template_or_placeholder | 2 | 28 | 1.9% | 2 |
| top1pct_sample | official_example | 1 | 15 | 1.0% | 0 |

1. **A few publishers supply the head.** Eleven source repositories account for
   all 50 head contents. Anthropic's two repositories supply 21 of them and
   49.3% of head occurrences; obra/superpowers supplies 11 more.
2. **The head spreads through projects, not catalogs.** No head content is a
   catalog entry, the median catalog share is 0.20, and owner counts are at
   least 92% of repository counts. These skills are installed into many
   independent projects.
3. **Below the head, catalogs dominate.** In the top-1% sample, 31 of 50
   contents are catalog entries and the median catalog share is 0.90. Eleven
   have a `risk` front-matter field, and eight of them also have `source` and
   `date_added`. A catalog added these fields, so the copied bytes are the
   catalog's version, not the author's.
4. **Exact hashes split skills into versions.** The 50 head contents have only
   40 distinct names: `pdf`, `docx`, `xlsx`, `pptx`, `skill-creator`,
   `grill-me`, `find-skills`, and `dispatching-parallel-agents` each appear
   twice and `frontend-design` three times.
5. **Some reuse is not deliberate.** Library packaging, placeholder files, and
   one owner's repositories also produce identical copies (case studies 3
   and 6).

## Case studies

### 1. Anthropic's example skills: official examples

Twenty head contents come from anthropics/skills (19 examples and a template)
and one from anthropics/claude-code. The document skills (`pdf`, `docx`, `xlsx`, `pptx`)
carry `license: Proprietary. LICENSE.txt has complete terms`; most others carry
`license: Complete terms in LICENSE.txt`. They travel together: 15 of the 20
contents from anthropics/skills have a `sibling_share` of at least 0.80, so at
least 80% of their repositories also hold another sampled Anthropic skill.

Copies preserve old versions. Five of these Anthropic skills (`pdf`, `docx`,
`xlsx`, `pptx`, `skill-creator`) appear in the head in two versions, and
`frontend-design` in three. The snapshot's copy of
anthropics/skills holds yet another `docx` (rank 12,027; 20 repositories) and
`pptx` (rank 23,855; 10 repositories). For these two skills, most copies hold a
version other than the one in the publisher's repository. The same repository's
`template-skill` (rank 24, 398 repositories) is a placeholder that authors are
meant to replace.

### 2. Superpowers: a workflow pack installed as a set

Eleven head contents (5,073 repository occurrences) come from obra/superpowers,
including `test-driven-development`, `systematic-debugging`, and
`brainstorming`. Their `sibling_share` ranges from 0.73 to 0.97: that share of
each content's repositories also holds another sampled superpowers skill. The median repository holding one contains 26 skill contents,
which fits a project's own agent folder rather than a catalog. Versions drift
here too: the snapshot's obra/superpowers holds a `using-superpowers` that ranks
3,093 (55 repositories), while the most-copied version ranks 44 (273
repositories). mattpocock/skills (5 head contents) and the taste-skill design
collection (3) are also installed into projects, with catalog shares of at most
0.17.

### 3. FastAPI: a skill shipped inside a library

Rank 7 is FastAPI's `fastapi` skill (573 repositories, 558 owners). FastAPI
includes the skill in its Python package, and 488 of the 573 repositories
(85.2%) contain it under a committed `site-packages/` folder, for example
`.venv/Lib/site-packages/fastapi/.agents/skills/fastapi/SKILL.md`. The median
repository holding it contains just this one skill. These are projects that
committed a virtual environment, not projects that adopted the skill. Across the
dataset, 1,054 skill files (44 distinct contents) in 851 repositories sit under
`site-packages/` or `node_modules/`. Most come from the fastapi (613
repositories), typer (179), streamlit (63), playwright (24), and mlflow (15)
packages.

### 4. A catalog entry: memory-forensics

`memory-forensics` (rank 2,353; 59 repositories, 56 owners) has a catalog share
of 1.0: the median repository holding it contains 1,318 skill contents. Its
exact copy is in sickn33/agentic-awesome-skills, whose version adds `risk`,
`source`, and `date_added` front matter; wshobson/agents holds a different
version of the same skill. The catalog's edit produced a new hash, and mirrors
of the catalog copied that hash. Other catalog entries in the sample include
K-Dense scientific skills (`matchms`, `matlab`, `scikit-learn`), Composio's
generated app automations (`ip2location-io-automation`,
`outlook-calendar-automation`), and translated everything-claude-code skills.

### 5. A framework bundle: BMAD

`bmad-pm` (rank 5,552; 41 repositories, 39 owners) is a 554-character launcher
whose description is just "pm agent". It loads the real agent definition from
`_bmad/bmm/agents`. The BMAD installer writes the same file into the folder of
each configured coding agent, so its 68 occurrences span 18 agent folders,
including `.claude`, `.github`, `.opencode`, `.gemini`, `.cursor`, `.cline`,
and `.windsurf`. Hermes Agent and Paperclip bundles spread differently: users
re-upload the framework's whole repository, as in paths like
`hermes-agent/optional-skills/productivity/shopify/SKILL.md`.

### 6. Copies that are not reuse

- Ranks 18,115 and 18,116 contain no skill text. Each file is a Git symbolic
  link stored as its target path, such as
  `../../../product-team/product-discovery/SKILL.md`. Across the dataset, 2,393
  distinct contents (11,070 repository occurrences) consist only of a relative
  path to a Markdown file: their trimmed text starts with `./` or `../` and ends
  in `.md`.
- `g-skl-tasks` (rank 9,959) appears in 24 repositories that all belong to
  Gald3r-Labs, one per platform-specific variant of its project template. The
  owner count (1) shows this; the repository count (24) does not.

## Implications for the reuse measurements

- Exact hashes split popular skills into versions. Grouping by name or text
  similarity would raise their counts and likely concentration (Task 3).
- Robustness checks should flag files under `site-packages/` or
  `node_modules/` and files that contain only a relative path.
- Owner counts should accompany repository counts, since one owner's
  repositories can carry many copies.
- Catalog mirrors inflate counts for catalog entries. `catalog_share`
  separates catalog spread from adoption in projects.

## Limitations

- One coder assigned the codes, and no inter-rater agreement was measured.
  Each rationale records the evidence so that a second coder can review it.
- Attribution relies on front matter, names, and co-occurrence. The snapshot
  holds only part of some publisher repositories, for example 3 SKILL.md files
  from anthropics/skills and 1 from obra/superpowers. A `not_found` source
  check therefore does not show that the publisher lacks the skill.
- With 50 contents, proportions in the top-1% sample are uncertain by about
  ±14 percentage points at 95% confidence.
- The head stratum is not random; its patterns describe only the 50 most-reused
  contents.
