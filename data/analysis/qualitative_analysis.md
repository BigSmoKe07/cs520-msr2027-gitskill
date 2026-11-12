# RQ1 qualitative analysis

This analysis codes 100 highly reused contents by who published them and how
they spread, such as official examples, templates, and catalog entries. Counts
come from the RQ1 table; evidence comes from the raw `artifacts` and `repos`
tables.

## Run

Needs the raw data and the RQ1 table:

```sh
.venv/bin/python scripts/classify_reused_skills.py
```

Files in `data/analysis/`:

- `qualitative_codes.csv` (input): hand-assigned category, source repository,
  and rationale per content.
- `qualitative_classification.csv`: one row per sampled content with its
  evidence and codes.
- `qualitative_summary.csv`: contents, repository occurrences, and catalog
  entries per stratum and category.

The script stops unless each sampled content has one code with a known
category, a rationale, and a matching name. To code a new sample, start from a
header-only codes file; the script writes the evidence, then stops.

## Sample

Contents rank by repository count, then owner count, then hash.

- **head**: ranks 1–50 (250–951 repositories each).
- **top1pct_sample**: the first 50 by hash among ranks 51–18,780. Hashes are
  unrelated to reuse, so this is a reproducible random sample. It spans ranks
  2,130–18,408 (13–60 repositories each).

## Evidence columns

| Column | Meaning |
| --- | --- |
| `repo_count`, `owner_count` | Distinct repositories and owners holding the content |
| `catalog_share` | Share of those repositories with 100+ distinct skill contents (catalog-like; about the top 1% of repositories) |
| `spread` | `catalog` if `catalog_share` is at least 0.5, else `projects` |
| `vendored_share` | Share of repositories holding it under `site-packages/` or `node_modules/` |
| `body_chars`, `has_scripts`, `has_references`, `description` | From the representative `artifacts` row |
| `common_path` | Most frequent file path |
| `most_starred_repo`, `most_starred_repo_stars` | Most-starred holder, not necessarily the origin |
| `source_evidence` | The coded source holds this exact content (`exact_copy`), a same-name skill (`same_name`), neither (`not_found`), or is absent from the snapshot (`not_in_snapshot`) |
| `sibling_share` | Share of repositories that also hold another sampled content with the same `source`; blank without a source |

## Codebook

Each content gets one category for who published it and why it is copied. The
first matching row applies.

| Category | Definition |
| --- | --- |
| `template_or_placeholder` | No task-specific instructions: authoring templates and placeholders, such as Git symlinks stored as path text |
| `official_example` | An AI coding-agent vendor's example skill for its own agent (Anthropic, Cursor) |
| `vendor_guidance` | A technology maintainer's skill for agents that use its product (Vercel, Supabase, FastAPI, Neon, Microsoft, Zoom, PixiJS, Composio) |
| `framework_bundle` | Ships inside an agent framework or method and is copied with it: installers write it into projects (BMAD, GSD), or users re-upload the framework (Hermes Agent, Paperclip) |
| `project_specific` | Written for one project, organization, or course; copies come from clones, course work, or one owner's repositories |
| `community_collection` | Part of a third-party skill library, plugin, or collection |

Catalogs carry skills of every category, so `spread` measures them instead of
a category. A **catalog entry** has at least half its repositories
catalog-like. `source` names the publishing repository or collection when
front matter (author, license, or source fields), an exact or same-name copy,
or co-occurrence with sibling skills identifies it; otherwise it is blank.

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

1. **A few publishers supply the head.** Eleven source repositories cover all
   50 head contents. Anthropic's two supply 21 of them (49.3% of head
   occurrences) and obra/superpowers 11.
2. **The head spreads through projects.** No head content is a catalog entry,
   the median catalog share is 0.20, and owner counts are at least 92% of
   repository counts.
3. **Below the head, catalogs dominate.** 31 of the 50 sampled contents are
   catalog entries, with a median catalog share of 0.90. Eleven have a `risk`
   front-matter field and eight also have `source` and `date_added`. A catalog
   added these fields, so the copies hold the catalog's bytes, not the
   author's.
4. **Exact hashes split skills into versions.** The 50 head contents have 40
   distinct names. `pdf`, `docx`, `xlsx`, `pptx`, `skill-creator`, `grill-me`,
   `find-skills`, and `dispatching-parallel-agents` appear twice and
   `frontend-design` three times.
5. **Some copies are accidental.** Library packaging, placeholder files, and
   one owner's repositories also create identical copies (case studies 3
   and 6).

## Case studies

### 1. Anthropic's example skills

anthropics/skills supplies 20 head contents (19 examples and a template) and
anthropics/claude-code one. The document skills (`pdf`, `docx`, `xlsx`, `pptx`)
carry `license: Proprietary. LICENSE.txt has complete terms`, and most others
`license: Complete terms in LICENSE.txt`. They travel together: 15 of the 20
from anthropics/skills have a `sibling_share` of 0.80 or more.

Copies keep old versions. `pdf`, `docx`, `xlsx`, `pptx`, and `skill-creator`
appear in the head twice and `frontend-design` three times. The snapshot's
anthropics/skills holds yet another `docx` (rank 12,027; 20 repositories) and
`pptx` (rank 23,855; 10), so most copies of these two differ from the
publisher's version. `template-skill` (rank 24, 398 repositories) is placeholder
text meant to be replaced.

### 2. Superpowers, a workflow pack

obra/superpowers supplies 11 head contents (5,073 occurrences), including
`test-driven-development`, `systematic-debugging`, and `brainstorming`, with
`sibling_share` from 0.73 to 0.97. The median repository holding one has 26
skill contents, the size of a project's agent folder, not a catalog. The
snapshot's obra/superpowers holds a `using-superpowers` ranked 3,093 (55
repositories); the most-copied version ranks 44 (273). mattpocock/skills (5
head contents) and taste-skill (3) also spread through projects, with catalog
shares of at most 0.17.

### 3. FastAPI, a skill shipped in a library

Rank 7 is FastAPI's `fastapi` skill (573 repositories, 558 owners). FastAPI
ships it inside its Python package, and 488 of the 573 repositories (85.2%)
hold it in a committed `site-packages/` folder, such as
`.venv/Lib/site-packages/fastapi/.agents/skills/fastapi/SKILL.md`. The median
holder has no other skill. These projects committed a virtual environment;
they did not choose the skill. Across the dataset, 1,054 skill files (44
contents) in 851 repositories sit under `site-packages/` or `node_modules/`,
mostly from fastapi (613 repositories), typer (179), streamlit (63),
playwright (24), and mlflow (15).

### 4. memory-forensics, a catalog entry

`memory-forensics` (rank 2,353; 59 repositories, 56 owners) has a catalog share
of 1.0, and the median holder has 1,318 skill contents. Its exact copy is in
sickn33/agentic-awesome-skills, whose version adds `risk`, `source`, and
`date_added`; wshobson/agents holds another version. The catalog's edit made a
new hash, which the catalog's mirrors copied. Other sampled catalog entries
include K-Dense scientific skills (`matchms`, `matlab`, `scikit-learn`),
Composio's generated automations (`ip2location-io-automation`,
`outlook-calendar-automation`), and translated everything-claude-code skills.

### 5. BMAD, a framework bundle

`bmad-pm` (rank 5,552; 41 repositories, 39 owners) is a 554-character launcher
described as "pm agent" that loads its agent from `_bmad/bmm/agents`. The BMAD
installer writes it into each configured agent's folder, so its 68
occurrences span 18 folders, including `.claude`, `.github`, `.opencode`,
`.gemini`, `.cursor`, `.cline`, and `.windsurf`. Hermes Agent and Paperclip
spread through whole-repository re-uploads, as in
`hermes-agent/optional-skills/productivity/shopify/SKILL.md`.

### 6. Copies that are not reuse

- Ranks 18,115 and 18,116 hold no skill text. Each is a Git symlink stored as
  its target path, such as `../../../product-team/product-discovery/SKILL.md`.
  Across the dataset, 2,393 contents (11,070 occurrences) are only a relative
  path: trimmed text that starts with `./` or `../` and ends in `.md`.
- `g-skl-tasks` (rank 9,959) is in 24 repositories, all owned by Gald3r-Labs,
  one per platform variant of its project template. Its owner count (1) shows
  this; its repository count (24) hides it.

## Implications

- Grouping versions by name or text similarity would raise counts for popular
  skills, and likely Task 3's concentration.
- Robustness checks should flag `site-packages/` and `node_modules/` paths and
  path-only files.
- Report owner counts alongside repository counts.
- `catalog_share` separates catalog mirroring from adoption in projects.

## Limitations

- One coder assigned the codes, and no inter-rater agreement was measured.
  Rationales record the evidence for a second coder.
- Attribution rests on front matter, names, and co-occurrence. The snapshot
  holds only part of some publisher repositories (3 SKILL.md files from
  anthropics/skills, 1 from obra/superpowers), so `not_found` does not mean the
  publisher lacks the skill.
- With 50 contents, top-1% sample proportions carry about ±14 percentage points
  of uncertainty at 95% confidence.
- The head is not random; its patterns describe only the 50 most-reused
  contents.
