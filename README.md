# MIT Zonoid and Compound-Harm Analysis

Standalone analysis of the MIT AI Incident Tracker export dated 10 June 2026.
The repository contains three connected, reproducible components:

1. an ordinal AIH pre-analysis used by the first Streamlit tab;
2. the accepted severity-level `2^5` pairwise Lorenz-zonoid analysis; and
3. the incident-level compound-harm criticality analysis.

The superseded raw-observation pairwise-zonoid branch has been removed.

## Data visibility

The Streamlit app exposes aggregate inputs and results only. It does not show
the full MIT export. To regenerate analyses locally, place the export at
`MIT/input.csv`; this path is ignored by Git.

The compound-harm result files contain only the incident fields required for
the calculations and audit, not the complete raw descriptions and source text.

## Repository structure

- `app.py`: Streamlit dashboard for ordinal AIH and pairwise `2^5` zonoids.
- `MIT/analyze_mit_ai_incidents.py`: creates aggregate AIH frequencies, scores,
  and ordered curve points.
- `MIT/generate_mit_lorenz_figures.py`: creates publication AIH figures from
  the aggregate results.
- `MIT/results/`: aggregate AIH inputs and results used by the app.
- `MIT/severity_level_2pow5/`: retained grouped severity-level analysis. Its
  five positive severity levels are the five observations whose 32 subsets are
  enumerated for each pathway pair.
- `MIT/compound_harm_criticality/`: retained incident-level analysis, including
  restricted-sample comparisons, four priority scenarios, baseline audits,
  validation checks, tests, figures, and the revised substantive findings.
- `requirements.txt`: minimal Streamlit runtime dependencies.

## Run the Streamlit app

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Regenerate the AIH pre-analysis

```powershell
py MIT\analyze_mit_ai_incidents.py --input MIT\input.csv
py MIT\generate_mit_lorenz_figures.py
```

## Regenerate the severity-level 2^5 analysis

```powershell
py MIT\severity_level_2pow5\scripts\compute_mit_pairwise_zonoid_2pow5.py `
  --input MIT\input.csv
```

See `MIT/severity_level_2pow5/README.md` for the grouped-observation
construction and concentration-index definitions.

## Regenerate the compound-harm analysis

Install its additional dependencies and run the analyses in sequence:

```powershell
py -m pip install -r MIT\compound_harm_criticality\requirements.txt

py MIT\compound_harm_criticality\scripts\analyze_compound_harms.py `
  --input MIT\input.csv

py MIT\compound_harm_criticality\scripts\analyze_priority_scenarios.py

py MIT\compound_harm_criticality\scripts\compare_worst_harm_baselines.py `
  --input MIT\input.csv

py MIT\compound_harm_criticality\scripts\validate_people_affected.py `
  --input MIT\input.csv

py MIT\compound_harm_criticality\scripts\run_zero_mapping_sensitivity.py `
  --input MIT\input.csv
```

Run the tests with:

```powershell
py -m unittest discover -s MIT\compound_harm_criticality\tests -v
```

The publication-facing interpretation is in
`MIT/compound_harm_criticality/REVISED_SUBSTANTIVE_RESULTS.md`.

## Streamlit Cloud

Streamlit Community Cloud selects the Python version from the app's Advanced
settings. Use Python 3.11 or 3.12 if a newer runtime cannot install the pinned
dependencies.
