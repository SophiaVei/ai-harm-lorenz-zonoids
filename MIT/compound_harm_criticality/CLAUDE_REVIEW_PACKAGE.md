# Files to send for independent review

Send the files below together. They are sufficient to inspect the revised
method, rerun it from the prepared incident profiles, and verify every revised
headline without sending the complete raw MIT export.

## Code and method

- `scripts/analyze_compound_harms.py`
- `scripts/analyze_priority_scenarios.py`
- `scripts/compare_worst_harm_baselines.py`
- `scripts/validate_people_affected.py`
- `scripts/run_zero_mapping_sensitivity.py`
- `tests/test_core.py`
- `tests/test_priority_scenarios.py`
- `README.md`
- `PRIORITY_SCENARIOS.md`
- `REVISED_SUBSTANTIVE_RESULTS.md`

## Principal data products

- `results/incident_profiles.csv`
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
- `results/people_affected_top10_overlap.csv`
- `results/noise_sensitivity.csv`
- `results/zero_mapping_sensitivity.csv`
- `results/data_audit.csv`

## Figures

- `results/plots/restricted_sample_pair_comparability.pdf`
- `results/plots/robust_incidents_across_priority_scenarios.pdf`
- `results/plots/priority_scenario_robust_set_overlap.pdf`
- `results/plots/people_affected_validation.pdf`
- `results/plots/noise_sensitivity.pdf`

The full workbook `results/mit_compound_harm_criticality.xlsx` can be sent as a
convenience, but it is not a substitute for the named CSV files because the
CSV names make each calculation and denominator explicit.

Ask the reviewer to check the following exact claims:

1. 21.96% incomparability for the level-3-or-higher sample and 18.93% for the
   level-4-or-higher sample.
2. 49 incidents robust under all four priority scenarios, all within both the
   MIT Direct-only and constructed Direct/Indirect level-4-plus sets.
3. 118 of the constructed 167 level-4-plus incidents are outside the common
   robust core.
4. The nine uniform-prior additions remain under the breadth-oriented prior
   but disappear under the severity-gradient and catastrophic-oriented priors.
5. Mean pairwise robust-set Jaccard is about 0.625, whereas four-way
   intersection-over-union is 0.434.
6. The people-affected proxy does not validate superiority of the proposed
   ranking.
