# MIT compound-harm criticality analysis

This folder applies the incident-level method proposed in *Anticipating hidden
severe harms in AI incidents* to the MIT AI Incident Tracker export dated
10 June 2026. It is deliberately separate from `severity_level_2pow5`.

## Relationship to the validated 2^5 analysis

`severity_level_2pow5` remains the correct analysis for the paper's grouped
severity-frequency Lorenz zonoids: the five positive severity levels are the
five grouped observations and all `2^5` subsets are enumerated. Nothing in
this folder replaces or modifies that analysis.

The present analysis asks a different question. Its observational units are
individual incidents. Each incident is represented by ten harm ratings, using
the worse of its Direct and Indirect ratings for each harm type. The resulting
profile is summarized by four nested threshold counts:

- `c2`: harm types rated at least 2;
- `c3`: harm types rated at least 3;
- `c4`: harm types rated at least 4;
- `c5`: harm types rated 5.

For any monotone severity utility, the incident score is a nonnegative
weighted sum of `(c2, c3, c4, c5)`. This makes it possible to compare incidents
without assuming equal spacing between the ordinal labels.

## Primary data decisions

1. Duplicate `incident_id` values are collapsed, retaining the first identical
   substantive record. The export contains one duplicated incident (`1378`).
2. The main analysis requires all ten worse-of-Direct/Indirect ratings to lie
   in `1..5`. Four incidents containing a `0` are excluded from the complete-
   case results and listed in `results/data_audit.csv`.
3. A sensitivity dataset maps those isolated zeros to level 1 and is used only
   to check whether this choice materially changes the conclusions.
4. The raw MIT export is never copied to this folder. Outputs contain only the
   fields needed to reproduce the calculations.

## Analyses

- **Baseline comparison:** worst recorded harm, number of level-4-or-5 harms,
  cumulative threshold burden, and equal-weight TOPSIS.
- **Partial ordering:** dominance, ties, and incomparability of incident
  threshold profiles.
- **Decision tipping:** for each pair of distinct profiles, the exact fraction
  of the nonnegative weight simplex that favors each profile, plus its linear
  decision boundary.
- **One-parameter illustration:** an optional utility family with equal
  increments through level 4 and a variable level-5 increment. This is a
  sensitivity device, not a general ordinal result.
- **SMAA-style robustness:** Monte Carlo acceptability for entry into the top
  10% across 100,000 uniformly sampled monotone priority vectors.
- **Rating-noise sensitivity:** adjacent-level perturbations at 10% and 20%.
- **Whole-database concentration:** empirical Lorenz-zonoid marginal views for
  `c2..c5` and a multivariate relative distance-Gini summary.

The proposal also suggests estimating priorities from the number of AIID news
reports attached to each incident. This analysis is run only when a verified
AIID incident/report-count file is supplied. MIT's `Number of occurrences`
field is not used as a substitute because it measures repeated occurrences,
not media attention.

## Run

From the repository root:

```powershell
py -3 MIT\compound_harm_criticality\scripts\analyze_compound_harms.py `
  --input C:\path\to\AI_Incident_Tracker_Export_10-Jun-2026.csv
```

Optional attention data must contain `incident_id` and `report_count`:

```powershell
py -3 MIT\compound_harm_criticality\scripts\analyze_compound_harms.py `
  --input C:\path\to\AI_Incident_Tracker_Export_10-Jun-2026.csv `
  --attention C:\path\to\aiid_report_counts.csv
```

All tabular outputs are also collected in
`results/mit_compound_harm_criticality.xlsx`. Publication-quality PDF and PNG
figures are written to `results/plots`.
