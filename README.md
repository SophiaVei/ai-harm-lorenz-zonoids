# MIT Zonoid / AIH Pre-analysis

Standalone MIT AI Incident Tracker analysis repository.

This repo contains the MIT Streamlit app, aggregate ordinal AIH pre-analysis outputs, and the final raw-data pairwise Lorenz zonoid outputs. It does not include AIAAIC analysis pages, sensitivity tabs, unrelated notebooks, or the full raw MIT export in the visible app or committed files.

## Data visibility

The Streamlit app shows only aggregate tables used for the AIH calculation:

- `(pathway, harm category, rating, frequency)` frequency tables
- AIH scores by pathway and harm category
- ordered Lorenz-curve points: `rating`, `freq`, `p_k`, `F_k`, and `normalized_rank`

The full MIT export and incident-level long table are intentionally not committed to the repository. To regenerate the analysis, place the MIT export locally as `MIT/input.csv` and run the scripts below. This local input file is ignored by Git.

## Contents

- `app.py`: Streamlit dashboard for the MIT ordinal AIH results.
- `MIT/analyze_mit_ai_incidents.py`: preprocesses a local MIT export and computes ordinal AIH by harm category and pathway.
- `MIT/generate_mit_lorenz_figures.py`: creates publication figures for the MIT AIH Lorenz-type curves.
- `MIT/create_final_raw_pairwise_zonoid_outputs.py`: creates the final raw-data pairwise Lorenz zonoid tables and plots.
- `MIT/results/mit_raw_pairwise_zonoid_final_tables.xlsx`: final Excel workbook with Table-1-style sheets for Direct--Indirect, Direct--Inferred, and Indirect--Inferred; raw pair frequency sheets; exact projected boundary vertices; and a summary sheet.
- `MIT/results/plots/raw_pairwise/mit_raw_pairwise_zonoid_final_boundary_panels.pdf`: final publication-quality pooled three-panel pairwise zonoid figure.
- `MIT/results/plots/raw_pairwise/mit_raw_pairwise_zonoid_final_boundary_panels.png`: PNG copy of the same figure.
- `MIT/results/plots/raw_pairwise/mit_raw_pairwise_zonoid_final_boundary_vertices.csv`: exact 2D projected zonoid boundary vertices used in the figure.
- `MIT/results/plots/raw_pairwise/mit_raw_pairwise_zonoid_final_summary.csv`: numeric summary for the three raw pathway-pair datasets.
- `MIT/results/`: aggregate MIT frequency tables, AIH scores, curve points, and final raw zonoid workbook.
- `figures/`: generated AIH Lorenz-curve PDF/PNG figures.
- `requirements.txt`: minimal Streamlit Cloud runtime dependencies.

## Run the Streamlit app

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Regenerate outputs

For local regeneration, install `matplotlib` and `openpyxl` as well because the figure and workbook scripts use them:

```powershell
py -m pip install matplotlib openpyxl
py MIT\analyze_mit_ai_incidents.py --input MIT\input.csv
py MIT\generate_mit_lorenz_figures.py
py MIT\create_final_raw_pairwise_zonoid_outputs.py
```

## Zonoid interpretation

The final zonoid outputs use the original MIT severity columns as quantitative raw observations. For each pathway pair, one raw bivariate observation is formed per incident-harm cell, for example `(Direct severity, Indirect severity)`. Cells where both pathway ratings are 0 are excluded because they represent absence of severity in both dimensions. The three pairwise datasets are therefore Direct--Indirect, Direct--Inferred, and Indirect--Inferred.

The paper's toy Table 1 has `n=5` because the toy dataset contains five bivariate observations. MIT does not have `n=5`: after excluding `(0,0)` cells, the pooled MIT raw pairwise datasets have thousands of observations. The final workbook therefore gives a compact Table-1-style representation by collapsing identical raw pairs, such as `(1,1)` or `(2,3)`, into frequency-weighted groups. The figure is the exact two-dimensional projected zonoid boundary from those same frequency-weighted raw pair generators. No harm-category `2^10` construction is used.

## Streamlit Cloud note

Streamlit Community Cloud chooses the Python version from the app's Advanced settings, not from `runtime.txt`. If dependency installation still selects Python 3.14 and fails, delete/redeploy the app or open Manage app -> Settings and select Python 3.11 or 3.12 in Advanced settings.

