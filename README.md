# Cross-repository reuse of agent skills (GitSkills, MSR 2027)

CS 520 course project, team GPT67: Enling Cao, Pavithra Gurusamy,
Guru Saran Kannan, Aidan Jiang.

We measure how often the same agent skill file appears in more than one GitHub
repository, how concentrated that reuse is, and which properties of a skill or
its repositories go with being copied.

Data: the [GitSkills dataset](https://huggingface.co/datasets/mvaccargiu/gitskills)
([paper](https://arxiv.org/abs/2608.10906)), `artifacts` and `repos`, 6.47 GB of
Parquet kept out of Git. Every number below comes from the full,
checksum-verified snapshot: 3,797,117 file occurrences, 1,877,981 distinct
contents, 282,200 repositories, 195,841 owner accounts.

A content is **reused** when the same `file_sha` appears in at least two
repositories; its **reuse count** is the number of repositories holding it.
Only byte-identical copies are detected, so edited copies are invisible and
every figure is a lower bound.

## What we found

### RQ1: how much reuse, and how concentrated?

| Measure | Value |
| --- | ---: |
| Contents in 2 or more repositories | 306,088 (16.30%) |
| Contents in exactly one repository | 83.70% |
| Contents in 2 or more owner accounts | 230,355 (12.27%) |
| Most-copied single content | 951 repositories |
| Top 1% of contents, share of all occurrences | 21.35% |
| Top 1% of contents, share of cross-repository copies | 51.95% |
| Contents accounting for half of all copies | 16,885 (0.90%) |
| Gini of reuse count, all contents / reused only | 0.377 / 0.522 |

Reuse is real but uncommon, and what there is concentrates hard: the top 1% of
contents carry more than half of all cross-repository copies. Hand-coding the
50 most-copied contents, each in 250 to 951 repositories, shows what they are:
official examples carry 47.4% of that head's occurrences, community collections
37.8%, and vendor guidance 13.0%. None of the 50 is one project's own work, and
in a sample of the wider top 1% such skills account for 3.8% of occurrences.

### RQ2: which properties go with reuse?

Fitting a negative binomial model to extra repositories over 1,480,032
contents. Ranges span the five models fitted, which differ in whether
repository terms are included, whether the most-reused 1% is trimmed, and
whether the outcome counts repositories or owner accounts:

| Skill property | Incidence rate ratio | Reading |
| --- | ---: | --- |
| Bundled reference files | 1.30–1.48 | Clearly more reuse |
| Skill body size | 1.17–1.35 per SD | More reuse |
| Description length | 0.74–0.89 per SD | Shorter descriptions, more reuse |
| Bundled scripts | 0.81–0.99 | Sign stable, but nothing survives once the repository terms are dropped |

The data is overdispersed about forty to one, so a Poisson model is not usable.

**Repository properties are reported separately, because they are coupled to
the outcome.** A content in N repositories has its repository features
aggregated over those same N repositories, so part of the association is
mechanical. Permutation nulls say how much. For stars it is most of it: shuffling
stars across content–repository rows, which keeps every repository count and the
whole star distribution, still reproduces about two thirds of the observed
association. For repository age it is far smaller, about a third of the association over
all contents and a fifth among reused ones, so age is mostly not an aggregation
artifact. Its sign, though, depends on the measure: positive by rank over all
contents (+0.080), negative by rank among reused contents (−0.226), marginally
positive in the adjusted model (IRR 1.036), while the oldest repositories have
the lowest chance of any reuse at all, 1.39% against 16.67% for the youngest.
Report the measure with the number.

**Primary language is reported as unusable, not as a finding.** A content in two
repositories with different languages has no majority, and an alphabetical
tie-break decides its mode; that settles 42.2% of all reused contents. Among
contents with one strictly most common language the spread across the top ten
falls from 41.4 points to 14.1 and HTML from 46.1% to 12.9%, so the
HTML-against-Shell contrast depends on the tie-break rather than standing apart
from it. HTML still leads Shell about six to one on those contents, but the two
columns disagree too much for either to carry a number, and the permutation null
inherits the same bias. Measuring this properly needs a different definition of
a skill's language, which this analysis does not have.

Full methods, sensitivity analyses, and limitations are in each member's
analysis document.

## Where things are

| Question | Member | Script | Write-up |
| --- | --- | --- | --- |
| Dataset construction | Aidan Jiang | `scripts/build_reuse_table.py` | [data/processed/README.md](data/processed/README.md) |
| RQ1 reuse prevalence | Enling Cao | `scripts/analyze_reuse_prevalence.py` | [data/README.md](data/README.md#reuse-prevalence) |
| RQ1 concentration | Pavithra Gurusamy | `scripts/analyze_reuse_concentration.py` | [concentration.md](data/analysis/concentration.md) |
| RQ1 what gets reused | Guru Saran Kannan | `scripts/classify_reused_skills.py` | [qualitative_analysis.md](data/analysis/qualitative_analysis.md) |
| RQ2 description length and readability | Aidan Jiang | `scripts/analyze_descriptions.py` | [description_analysis.md](data/analysis/description_analysis.md) |
| RQ2 skill structure and bundled files | Enling Cao | `scripts/analyze_structure.py` | [structure_analysis.md](data/analysis/structure_analysis.md) |
| RQ2 repository characteristics | Pavithra Gurusamy | `scripts/analyze_repositories.py` | [repository_analysis.md](data/analysis/repository_analysis.md) |
| RQ2 statistical modelling | Guru Saran Kannan | `scripts/model_reuse.py` | [modeling_analysis.md](data/analysis/modeling_analysis.md) |

[data/README.md](data/README.md) covers the tables and every script's inputs and
outputs; [data/relationships.md](data/relationships.md) covers the schema and
the join. Charts and result tables live in `data/analysis/`.

## Reproducing

Needs Python 3, `curl`, internet access for the download, about 7 GB of disk,
and roughly 8 GB of free memory for the regression fits.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run from the project root, in this order. Each step checks its inputs and stops
with a named error rather than producing a quiet wrong answer.

```sh
.venv/bin/python scripts/download_data.py            # 6.47 GB, size and SHA-256 verified
.venv/bin/python scripts/build_reuse_table.py        # RQ1 content-repository table
.venv/bin/python scripts/analyze_reuse_prevalence.py # also writes reuse_by_content.csv
.venv/bin/python scripts/analyze_reuse_concentration.py
.venv/bin/python scripts/classify_reused_skills.py   # uses the hand codes already in analysis/
.venv/bin/python scripts/analyze_descriptions.py
.venv/bin/python scripts/analyze_structure.py
.venv/bin/python scripts/analyze_repositories.py
.venv/bin/python scripts/model_reuse.py              # needs the three RQ2 feature tables above
```

`scripts/inspect_schema.py` rewrites the schema report and builds nothing.
The largest step is the modelling, at roughly half an hour.

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Those checks are fixture-based and need no raw data, so GitHub Actions runs them
on every push and pull request ([.github/workflows/tests.yml](.github/workflows/tests.yml)).

Raw data and the feature Parquet files stay out of Git; every committed CSV,
chart, summary, and audit record is reproducible from the commands above. Reruns
of DuckDB's parallel `corr()` differ in the last few decimal digits, which is
expected and does not change any reported figure.

## Limitations

- Content hashes match byte-identical files only, so modified copies are
  missed and all reuse figures are lower bounds.
- The dataset enriches one representative per content with the skill's full
  text and folder contents, so skill-level features describe that
  representative. Repository metadata comes from the separate repository table
  covering all 282,200 repositories, so the medians are taken over genuinely
  differing values (median and maximum stars differ for 85.2% of reused
  contents). No field identifies which repository created a skill, so
  repository-level results describe where a skill was found, not where it came
  from.
- Everything reported is an association. Nothing here supports a causal claim.
- 21.2% of contents fall outside the RQ2 model sample, mostly for a missing
  description or a truncated composition, and they are not missing at random.
- Forks are 3 of 282,200 repositories, so the planned fork robustness check
  cannot distinguish anything on this dataset.

## The report

`report/report.tex` is the final write-up; `report/report.pdf` is the built
copy. Rebuild it with a TeX Live installation:

```
cd report
pdflatex report.tex && bibtex report && pdflatex report.tex && pdflatex report.tex
```

Every table and figure in the report comes from a committed output of the
pipeline above:

| Report item | Produced by | Output read |
| --- | --- | --- |
| Table 1 (data points per analysis) | all scripts | each `*_summary.json` / `*.csv` |
| Table 2 (concentration) | `analyze_reuse_concentration.py` | `concentration_metrics.csv` |
| Table 3 (negative binomial) | `model_reuse.py` | `modeling_coefficients.csv` |
| Table 4 (permutation nulls) | `analyze_repositories.py` | `repository_correlations.csv` |
| Figure 1 (concentration curve) | `analyze_reuse_concentration.py` | `concentration_curve.png` |
| Figure 2 (language tie-break) | `analyze_repositories.py` | `repository_language_reuse.png` |
| RQ1 prevalence figures | `analyze_reuse_prevalence.py` | `reuse_summary.csv` |
| Head/top-1% coding shares | `classify_reused_skills.py` | `qualitative_summary.csv` |
| Description correlations | `analyze_descriptions.py` | `description_correlations.csv`, `description_groups.csv` |
| Structure prevalences | `analyze_structure.py` | `structure_resource_groups.csv` |
| Overdispersion, fit check | `model_reuse.py` | `modeling_summary.json`, `modeling_fit_check.csv` |

[plan.md](plan.md) is the task split; [project_overview.md](project_overview.md)
is the original proposal.
