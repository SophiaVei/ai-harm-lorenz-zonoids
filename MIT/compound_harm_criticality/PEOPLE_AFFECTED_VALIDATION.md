# Secondary people-affected validation

The MIT export contains four estimated population-size fields: reported and
inferred numbers harmed, and reported and inferred numbers exposed to risk.
They can overlap, so the validation proxy is the maximum of the four values for
each incident rather than their sum.

Run after the main analysis:

```powershell
py -3 MIT\compound_harm_criticality\scripts\validate_people_affected.py `
  --input C:\path\to\AI_Incident_Tracker_Export_10-Jun-2026.csv
```

This is a secondary convergent-validity check. It is not used to define the
compound-harm score, and it is not a replacement for the proposed AIID news-
report attention variable. Population estimates are highly skewed, partly
inferred, and may be rounded; interpretation should focus on rank association
rather than linear effect size.
