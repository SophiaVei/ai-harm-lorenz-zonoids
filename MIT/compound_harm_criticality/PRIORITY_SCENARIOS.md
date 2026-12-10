# Substantive-sample and priority-scenario analysis

The first run used a symmetric Dirichlet distribution over the four normalized
severity-transition weights. This supplement checks whether its conclusions
survive changes in that reference distribution.

Four scenarios are used. Each has total Dirichlet concentration 4 so that the
main intended difference is its expected priority vector:

| Scenario | Expected `(w2,w3,w4,w5)` |
|---|---|
| Uniform increments | `(0.25,0.25,0.25,0.25)` |
| Breadth-oriented | `(0.50,0.20,0.15,0.15)` |
| Severity gradient | `(0.10,0.20,0.30,0.40)` |
| Catastrophic-oriented | `(0.10,0.10,0.20,0.60)` |

These are transparent stress-test scenarios, not estimates of social
preferences and not a claim that these four possibilities exhaust every
reasonable value system.

The supplement also repeats pairwise dominance for:

1. all 1,493 complete incidents;
2. incidents with at least one Substantial-or-higher harm (`c3 >= 1`);
3. incidents with at least one Severe-or-Catastrophic harm (`c4 >= 1`).

Run after the main analysis:

```powershell
py -3 MIT\compound_harm_criticality\scripts\analyze_priority_scenarios.py
```

The principal outputs are `restricted_pair_comparisons.csv`,
`priority_scenario_definitions.csv`, `priority_scenario_acceptability.csv`,
`cross_scenario_robust_core.csv`, and `substantive_robustness_summary.csv`.
