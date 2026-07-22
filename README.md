# MIT Zonoid / AIH Pre-analysis

Standalone MIT AI Incident Tracker analysis repository.

This repo contains the MIT Streamlit app, aggregate ordinal AIH pre-analysis outputs, and the raw-data pairwise Lorenz zonoid outputs. It does not include AIAAIC analysis pages, sensitivity tabs, unrelated notebooks, or the full raw MIT export in the visible app or committed files.

## Data visibility

The Streamlit app shows only aggregate tables used for the AIH calculation:

- `(pathway, harm category, rating, frequency)` frequency tables
- AIH scores by pathway and harm category
- ordered Lorenz-curve points: `rating`, `freq`, `p_k`, `F_k`, and `normalized_rank`

The full MIT export and incident-level long table are intentionally not committed to the repository. To regenerate the analysis, place the MIT export locally as `MIT/input.csv` and run the analysis scripts. This local input file is ignored by Git.

## Contents

- `app.py`: Streamlit dashboard for the MIT ordinal AIH results.
- `MIT/analyze_mit_ai_incidents.py`: preprocesses a local MIT export and computes ordinal AIH by harm category and pathway.
- `MIT/generate_mit_lorenz_figures.py`: creates publication figures for the MIT Lorenz-type curves.
- `MIT/create_raw_pairwise_zonoid_tables.py`: creates the Excel workbook with Table-1-style raw pathway-pair tables for Direct--Indirect, Direct--Inferred, and Indirect--Inferred.
- `MIT/compute_mit_raw_pairwise_zonoid.py`: computes sampled pairwise empirical zonoid projections directly from raw incident-harm severity vectors. Exact subset enumeration is infeasible at MIT scale, so the script samples subsets across subset sizes.
- `MIT/results/`: aggregate MIT frequency tables, AIH scores, curve points, and the raw pairwise zonoid Excel workbook.
- `MIT/results/plots/raw_pairwise/`: plots and summaries calculated from raw MIT pathway-pair observations.
- `figures/`: generated AIH Lorenz-curve PDF/PNG figures.
- `requirements.txt`: minimal Streamlit Cloud runtime dependencies.

## Run the Streamlit app

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Regenerate analysis outputs

For local regeneration, install `matplotlib`, `scipy`, and `openpyxl` as well because the figure, workbook, and zonoid scripts use them:

```powershell
py -m pip install matplotlib scipy openpyxl
py MIT\analyze_mit_ai_incidents.py --input MIT\input.csv
py MIT\generate_mit_lorenz_figures.py
py MIT\create_raw_pairwise_zonoid_tables.py
py MIT\compute_mit_raw_pairwise_zonoid.py --input MIT\input.csv
```

The AIH calculation treats MIT severity ratings as ordinal levels from 0 to 5 and uses aggregate rating-frequency tables. The raw pairwise zonoid workflow uses the original incident-harm severity cells directly. For each pathway pair, cells where both pathway severities are 0 are excluded, and the observed raw pairs such as `(1,1)`, `(1,2)`, or `(3,4)` define the bivariate observations. The Excel workbook collapses identical raw pairs into frequency-weighted Table-1-style rows, while the plot script samples subsets from the underlying repeated raw observations.

## Streamlit Cloud note

Streamlit Community Cloud chooses the Python version from the app's Advanced settings, not from `runtime.txt`. If dependency installation still selects Python 3.14 and fails, delete/redeploy the app or open Manage app -> Settings and select Python 3.11 or 3.12 in Advanced settings.
