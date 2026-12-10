# Zero-to-level-1 sensitivity

The primary analysis excludes four incidents whose worse-of-Direct/Indirect
profiles contain one or more zero ratings. To check that this choice is not
driving the results, run:

```powershell
py -3 MIT\compound_harm_criticality\scripts\run_zero_mapping_sensitivity.py `
  --input C:\path\to\AI_Incident_Tracker_Export_10-Jun-2026.csv
```

This retains all 1,497 unique incidents after mapping the isolated zeros to
the lowest positive rating (1). It compares top-decile acceptability and
dominance-comparability with the primary complete-case analysis. Outputs are
clearly labelled as sensitivity results and are appended to the results Excel
workbook; they never overwrite the primary incident profiles.
