# Revised substantive findings

This document supersedes the initial headline interpretation in `RESULTS.md`.
It incorporates restricted-sample pair comparisons, four explicit priority
scenarios, the MIT Direct-only baseline audit, and the available validation
checks. The scenarios are sensitivity analyses, not estimates of social
preferences.

## Analysis population

The primary complete-case sample contains 1,493 incidents represented by the
four nested threshold counts `(c2,c3,c4,c5)`. Of these incidents:

- 295 have no harm above level 1;
- 487 have at least one level-3-or-higher harm;
- 167 have at least one level-4-or-higher harm;
- 43 have at least two level-4-or-higher harm types;
- 15 have at least one level-5 harm; and
- 8 have both at least two level-4-or-higher harms and a level-5 harm.

These counts explain why an all-incident pair analysis is dominated by easy,
low-severity comparisons.

## Finding 1: consequential comparisons often require priorities

Across all incidents, 7.49% of unordered pairs have incomparable threshold
profiles. This is not the most informative headline because many pairs involve
only negligible or minor harms. In the restricted samples, the incomparability
rate is:

- **21.96%** among the 487 incidents with at least one level-3-or-higher harm;
- **18.93%** among the 167 incidents with at least one level-4-or-higher harm.

Thus, roughly one in five comparisons among consequential incidents cannot be
resolved by ordinal dominance alone. A judgement about the relative importance
of breadth and severity is required.

## Finding 2: 49 incidents form a cross-scenario robust core

Top-decile acceptability was recalculated under four Dirichlet stress-test
scenarios over the normalized severity-transition weights `(w2,w3,w4,w5)`:

| Scenario | Expected transition weights | Robust incidents |
|---|---:|---:|
| Uniform increments | `(0.25,0.25,0.25,0.25)` | 61 |
| Breadth-oriented | `(0.50,0.20,0.15,0.15)` | 85 |
| Severity gradient | `(0.10,0.20,0.30,0.40)` | 75 |
| Catastrophic-oriented | `(0.10,0.10,0.20,0.60)` | 57 |

An incident is robust within a scenario when its fractional top-decile
acceptability is at least 0.90. **Forty-nine incidents are robust in every
scenario.** All 49 are among the 167 incidents selected by the constructed
worse-of-Direct/Indirect level-4-plus rule. The remaining **118 of 167** are the
contested set: the severe-harm baseline selects them, but their top-decile
status is not robust across the four priority models.

The intersection of all four robust sets divided by their union is 0.434. The
mean pairwise Jaccard overlap is 0.625 and the median is 0.639. Therefore any
statement that the lists overlap by "about 60%" must be identified specifically
as average pairwise overlap, not as four-way intersection-over-union.

## Finding 3: the nine uniform-prior additions are not a robust headline

Under the uniform scenario, nine robust incidents fall outside the constructed
level-4-plus baseline. The same nine remain robust in the breadth-oriented
scenario, but none remains robust under the severity-gradient or
catastrophic-oriented scenarios. They illustrate the breadth-versus-intensity
tradeoff, but they are not evidence of nine universally missed severe cases.

## Baseline terminology

The exported MIT field `Highest Severity Score (in any single category)` is
the maximum Direct severity in every analyzed row. At the top-decile cutoff of
4, this MIT Direct-only field selects 161 incidents. The analysis construction,
which takes the worse of Direct and Indirect for each harm type and then the
maximum, selects 167 incidents. Six incidents are added by the construction.

The 49-incident cross-scenario core lies inside both selected sets. Accordingly,
the paper can use the robust-core result, but it must call the 167-incident set
the **constructed worse-of-Direct/Indirect baseline**, not MIT's own worst-harm
rule.

## Findings that should not lead the paper

- The all-sample 80.71% dominance-comparable rate is inflated by easy,
  low-severity comparisons.
- The 38.94% exact-half result weights profile pairs by represented incident
  pairs. Only 11.09% of the 956 distinct incomparable profile-pair types are
  exact halves, and exact halves are partly induced by the symmetric prior.
- The nine additions under uniform weights are scenario-dependent.
- The motivating compound-severe pattern is uncommon in this export: only 43
  incidents have at least two level-4-or-higher harms, and only 8 combine that
  condition with a level-5 harm.

## Validation status

The rowwise maximum of the four MIT people-affected fields is only a proxy, not
an independent ground truth. Its Spearman correlations are 0.421 with equal-
weight TOPSIS, 0.408 with cumulative threshold burden, 0.375 with constructed
worst harm, 0.363 with severe-harm count, and 0.342 with uniform-prior
acceptability. This check does **not** establish that the proposed ranking is
better than the comparators.

Adjacent-level perturbation tests still support procedural stability, but they
perturb the ten constructed worse-of-Direct/Indirect ratings and do not replace
external validation or a coder-reliability study.

The strongest next validation is an independently sourced outcome such as
verified AI Incident Database report counts, a human-coded benchmark, or later
follow-up reporting. Until then, the defensible contribution is a transparent
method, the one-in-five restricted-sample incomparability result, and the
49-versus-118 robust/contested decomposition.

## Files supporting these statements

- `results/restricted_pair_comparisons.csv`
- `results/restricted_tipping_summary.csv`
- `results/priority_scenario_definitions.csv`
- `results/priority_scenario_acceptability.csv`
- `results/priority_scenario_overlap.csv`
- `results/cross_scenario_robust_core.csv`
- `results/substantive_robustness_summary.csv`
- `results/worst_harm_baseline_comparison.csv`
- `results/worst_harm_baseline_membership.csv`
- `results/people_affected_validation_correlations.csv`
- `results/noise_sensitivity.csv`
