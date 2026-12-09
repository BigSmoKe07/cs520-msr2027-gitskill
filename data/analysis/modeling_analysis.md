# RQ2: Which properties are associated with reuse?

Research question: which skill-level and repository-level properties have the
strongest associations with a content's copy count, after accounting for the
others?

Everything here is an association. Nothing identifies a cause, and the
repository features are aggregated over the same repositories that define the
outcome, so part of their association is mechanical. That is why a
skill-features-only model is fitted beside the full one, and why the
skill-level terms, not the repository ones, carry the headline.

## Model sample

1,480,032 of 1,877,981 contents (78.8%). The 397,949 exclusions are complete
cases on the main predictors, and they overlap:

| Reason | Contents |
| --- | ---: |
| No description | 229,220 |
| Truncated composition (Member 2's main resource scope) | 252,250 |
| Resource flags unknown | 1,544 |
| No repository metadata | 674 |
| No primary language recorded | 674 |

Only 6 contents in the sample touch a fork, so the fork robustness check the
project overview promised cannot distinguish anything and is not reported as
one.

## The outcome and the family

The outcome is `repo_count - 1`, the extra repositories beyond the first.
`repo_count` is at least 1 by construction and has no zeros, so a count model
fitted to it would be misspecified; the shifted count has a real zero for the
84.7% of contents that appear in exactly one repository.

| Quantity | Value |
| --- | ---: |
| Mean extra repositories | 0.7459 |
| Variance | 29.7171 |
| Variance / mean | 39.84 |
| Maximum | 950 |
| Poisson Pearson chi-square / df | 20.94 |
| Negative binomial alpha (profile likelihood) | 12.356 |
| Log-likelihood gain over Poisson | 2,063,699 |

The data is overdispersed by roughly forty to one, so the negative binomial is
required rather than preferred. Alpha is found by profile likelihood over a
golden-section search on log alpha. Two cheaper estimators were tried first and
rejected during development: joint maximum likelihood from default start values
collapsed to the Poisson boundary (alpha near 5e-9) and failed to invert its
Hessian, and the Cameron-Trivedi moment estimator returned about 40, far from
the likelihood maximum near 12. The committed script fits neither, so those two
numbers are a record of why the profile search is used, not reproducible
output.

**The negative binomial is much better but still not enough.** By decile of
the fitted value, it closes most of the gap the Poisson leaves, yet it still
understates the variance of the most-copied contents: in the top decile the
observed variance is 171.1 against the 42.5 the model implies, and 52.4
against 21.8 in the ninth. Standard errors in that tail should be read as
optimistic. `modeling_fit_check.csv` has every decile.

## Findings

### Skill features, the robust result

Fitted without any repository term, so nothing is coupled to the outcome.
Continuous terms are per standard deviation of `log1p`; binary terms are
present against absent.

| Term | IRR | 95% CI | Reading |
| --- | ---: | --- | --- |
| `has_references` | 1.479 | 1.456–1.502 | Bundled reference files go with more extra copies |
| `log_body_chars` | 1.354 | 1.344–1.364 | Longer skill bodies go with more copies |
| `log_description_words` | 0.738 | 0.733–0.744 | Shorter descriptions go with more copies |
| `has_scripts` | 0.985 | 0.964–1.006 | No association; the interval spans 1 (p = 0.15) |

This model was fitted on the untrimmed sample with repository count as the
outcome only, so these are its largest values rather than a range. Across all
five models the stable ranges are 1.30–1.48 for `has_references`, 1.17–1.35 for
`log_body_chars`, and 0.74–0.89 for `log_description_words`. Quote the ranges,
not the single largest figure.

The direction on descriptions answers Member 1's question: shorter descriptions
are associated with more reuse, and the adjusted association is far larger than
the raw Spearman of −0.0202 suggests.

**Scripts and reference files behave differently, and only references hold up.**
In the full model `has_scripts` is 0.806, which would read as scripts
suppressing reuse. Drop the repository terms and it moves to 0.985, with an
interval covering 1 and p = 0.15. It stays below 1 in all five models, so the
sign never flips; what the skill-only model shows is that the distance from 1
depends on the repository controls. The honest statement is that bundled
scripts have no association that survives without those terms. Bundled
reference files keep a clear one in every model fitted.

### The full model

| Term | IRR | 95% CI |
| --- | ---: | --- |
| `has_references` | 1.306 | 1.287–1.326 |
| `log_body_chars` | 1.247 | 1.238–1.256 |
| `log_median_repo_age_days` | 1.036 | 1.029–1.043 |
| `log_description_words` | 0.794 | 0.788–0.799 |
| `has_scripts` | 0.806 | 0.790–0.822 |
| `log_median_stars` | 0.643 | 0.638–0.647 |
| `language_HTML` | 0.765 | 0.746–0.785 |
| `language_C#` | 0.569 | 0.541–0.598 |
| `language_TypeScript` | 0.472 | 0.464–0.481 |
| `language_JavaScript` | 0.397 | 0.388–0.406 |
| `language_other` | 0.269 | 0.262–0.275 |
| `language_Go` | 0.262 | 0.250–0.274 |
| `language_Rust` | 0.181 | 0.172–0.190 |
| `language_none` | 0.131 | 0.127–0.134 |
| `language_Shell` | 0.097 | 0.094–0.100 |

Languages are against Python, the largest category, and every other language
carries a lower expected count. Read none of them as an effect of a language:
Member 3 reports that an alphabetical tie-break decides the modal language for
42.16% of reused contents, and a tie can only arise in a reused content, so
these dummies are assigned partly by the outcome they are regressed on. They
are left in because dropping a term that correlates with the others would move
the rest; the model to read for the skill-level terms is the skill-only one,
which has no language term at all. `modeling_coefficients.csv` has standard
errors, z, and p for every term in every model.

`log_median_stars` at 0.643 is the largest coefficient in the full model, but it
should not be headlined. Member 3's permutation null shows that aggregating a
heavy-tailed variable over N repositories produces much of the star
association on its own. Median age was given the same null and behaves
differently: it accounts for about a third of the all-contents rank association
and a fifth of the reused-only one, so age is much less contaminated than stars.
That null was run on Spearman rho, not on this model's coefficient, so it is
grounds for treating `log_median_repo_age_days` as less suspect, not for calling
it clean; at 1.036 it is a small effect either way, and Member 3 reports that
its sign changes with the measure. The modal language is worse than coupled:
Member 3 reports that an alphabetical tie-break decides it for 42.16% of reused
contents, because a content in two repositories with two languages has no
majority, and only a reused content can tie. The language terms are therefore
tied to the outcome and carry no interpretation; the skill-only model, which
omits them, is the one to read.

### Readability

On the 1,348,336 contents with a scorable description, one standard deviation
of estimated Flesch Reading Ease carries an IRR of 0.927: descriptions that
score as **easier** go with slightly fewer copies, not more. It is a small
effect, and it runs against the intuition that simpler descriptions spread
further. Flesch is null for the other contents, so it is excluded from the main
model rather than imputed.

### Robustness

Incidence rate ratios for the skill terms across every model fitted:

| Model | n | alpha | desc. words | body chars | scripts | references |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Main | 1,480,032 | 12.356 | 0.794 | 1.247 | 0.806 | 1.306 |
| Skill features only | 1,480,032 | 15.038 | 0.738 | 1.354 | **0.985** | 1.479 |
| Excluding above P99 reuse | 1,465,540 | 8.341 | 0.891 | 1.170 | 0.949 | 1.299 |
| Owner count as outcome | 1,480,032 | 15.752 | 0.779 | 1.264 | 0.811 | 1.327 |
| Readability subset | 1,348,336 | 11.796 | 0.766 | 1.226 | 0.848 | 1.355 |

No sign changes in any model, `has_scripts` included; only its distance from 1
moves, and only in the skill-only model does its interval cover 1. Trimming the
most reused 1% attenuates every effect, as expected when the tail carries most
of the variation, but reverses nothing. Replacing repository count with owner
count, which is the stricter reuse definition in the project overview, changes
almost nothing, so the results are not an artifact of one owner spreading a
skill across their own repositories.

### Spearman correlations

| Feature | All available | Model sample |
| --- | ---: | ---: |
| `description_words` | −0.0185 | −0.0202 |
| `description_chars` | −0.0069 | −0.0060 |
| `flesch_reading_ease` | −0.0626 | −0.0689 |
| `body_chars` | 0.0458 | 0.0713 |
| `median_stars` | 0.0995 | 0.0822 |
| `max_stars` | 0.3339 | 0.3395 |
| `median_repo_age_days` | 0.0800 | 0.0431 |

Spearman rho against repository count, average ranks for ties;
`modeling_correlations.csv` also has the owner-count column. Every
skill-level correlation is near zero, and the two largest values belong to the
aggregates most coupled to the outcome. Taken alone these would suggest that
nothing is associated with reuse.

The regression does not contradict that; it measures something else. An IRR is
a ratio of mean extra repositories, which the heavy tail dominates, while
Spearman compares ranks, where 84.7% of contents are tied at zero extra
repositories and the tail is compressed into a handful of ranks. The unadjusted
group means show the two agree once the scale matches: contents with reference
files average 0.9167 extra repositories against 0.6785 without, a ratio of
1.35, close to the 1.479 of the skill-only model. The adjustment is not what
makes the difference. Reporting both is still worthwhile, because they answer
different questions: Spearman asks whether a feature orders contents, the IRR
asks how much it multiplies the expected count.

### Unadjusted group means

| Feature | Contents | Mean repositories | Reused in 2+ repositories |
| --- | ---: | ---: | ---: |
| Without scripts | 1,297,914 | 1.7289 | 15.21% |
| With scripts | 182,118 | 1.8672 | 15.97% |
| Without references | 1,061,265 | 1.6785 | 14.49% |
| With references | 418,767 | 1.9167 | 17.36% |

Model-sample versions of Member 2's comparison, for reference.

## Method

| Decision | Choice |
| --- | --- |
| Unit | One row per `content_hash`, joined 1:1 across the three feature tables |
| Outcome | `repo_count - 1`; `owner_count - 1` as a robustness check |
| Family | Negative binomial (NB2), dispersion by profile likelihood |
| Continuous terms | `log1p` then standardized, so IRR reads per standard deviation |
| Binary terms | Present against absent |
| Language | Top 9 by content count plus `other`, against Python |
| Missing data | Complete cases; nothing imputed |

The script asserts that all three feature tables hold 1,877,981 rows with
unique hashes, that the three-way join does not change the row count, that
`repo_count` and `owner_count` agree across all three, that the design matrix
is full rank, that every fit converges, that the negative binomial beats the
Poisson, and that the dispersion search did not stop at its bracket. It
re-hashes the three input tables afterwards and fails if any changed.

## Limitations

- Associations only. No design here supports a causal claim.
- Repository aggregates are computed over the repositories that define the
  outcome. The skill-only model is the uncoupled comparison; prefer it.
- At n = 1,480,032 every p-value for a real effect is effectively zero. Read
  the intervals and the IRRs, not the significance.
- The negative binomial still understates variance in the top deciles, so tail
  standard errors are optimistic.
- Only byte-identical copies are detected, so edited copies are invisible, and
  structure flags come from one representative per content.
- 21.2% of contents are outside the model sample, mostly for a missing
  description or a truncated composition. Those are not missing at random.

## Outputs

| File | Contents |
| --- | --- |
| `modeling_combined_preview.csv` | First 20 rows of the combined feature table |
| `modeling_coefficients.csv` | Every term of every model, with IRR, CI, z, p |
| `modeling_correlations.csv` | Spearman rho per feature and scope |
| `modeling_categorical.csv` | Unadjusted group statistics |
| `modeling_dispersion_profile.csv` | Log-likelihood at each alpha tried |
| `modeling_fit_check.csv` | Observed against implied variance by fitted decile |
| `modeling_coefficients.png` | Full-model IRR forest plot, skill against repository terms |
| `modeling_overdispersion.png` | Variance against mean, observed, Poisson, negative binomial |
| `modeling_summary.json` | Headline metrics and robustness summary |
| `modeling_audit.json` | Every validation result, input hash, and scaling constant |

The join itself is kept as `data/processed/rq2_combined_features.parquet`
(ignored by Git, hash recorded in `modeling_audit.json`): one row per content
with all three members' features and an `in_model_sample` flag marking the
1,480,032 rows fitted here. Anyone extending this analysis can read that table
instead of repeating the three-way join.

## Reproduce

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_descriptions.py
.venv/bin/python scripts/analyze_structure.py
.venv/bin/python scripts/analyze_repositories.py
.venv/bin/python scripts/model_reuse.py
.venv/bin/python -m unittest discover -s tests -v
```

The fits need roughly 8 GB of memory; the script frees each design matrix
before building the next.
