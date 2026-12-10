# MIT Severity-Level Lorenz Zonoids

Standalone analysis of the MIT AI Incident Tracker export dated 10 June 2026.
The paper's workflow has two parts:

1. an ordinal AIH pre-analysis used by the first Streamlit tab;
2. the severity-level `2^5` pairwise Lorenz-zonoid analysis and concentration indices.

The later incident-level experiments are in a separate repository.
[MIT_compound_harm_criticality](https://github.com/SophiaVei/MIT_compound_harm_criticality)

## Data visibility

The Streamlit app exposes aggregate inputs and results only. It does not show
the full MIT export. To regenerate analyses locally, place the export at
`MIT/input.csv`; this path is ignored by Git.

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
- `requirements.txt`: minimal Streamlit runtime dependencies.

## Run the Streamlit app

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Regenerate the AIH pre-analysis

Install the base dependencies and the additional plotting and Excel
dependencies before regenerating output.

```powershell
py -m pip install -r requirements.txt
py -m pip install matplotlib openpyxl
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

## Streamlit Cloud

Streamlit Community Cloud selects the Python version from the app's Advanced
settings. Use Python 3.11 or 3.12 if a newer runtime cannot install the pinned
dependencies.
