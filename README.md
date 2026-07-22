# MIT Zonoid / AIH Pre-analysis

Standalone MIT AI Incident Tracker analysis repository.

This repo contains only the MIT Streamlit app and aggregate outputs for the ordinal AIH pre-analysis that precedes the later multidimensional Lorenz zonoid calculation. It does not include AIAAIC analysis pages, sensitivity tabs, unrelated notebooks, or raw incident-level data in the visible app or committed files.

## Data visibility

The Streamlit app shows only aggregate tables used for the AIH calculation:

- `(pathway, harm category, rating, frequency)` frequency tables
- AIH scores by pathway and harm category
- ordered Lorenz-curve points: `rating`, `freq`, `p_k`, `F_k`, and `normalized_rank`

The full MIT export and incident-level long table are intentionally not committed to the repository. To regenerate the analysis, place the MIT export locally as `MIT/input.csv` and run the analysis script. This local input file is ignored by Git.

## Contents

- `app.py`: Streamlit dashboard for the MIT ordinal AIH results.
- `MIT/analyze_mit_ai_incidents.py`: preprocesses a local MIT export and computes ordinal AIH by harm category and pathway.
- `MIT/generate_mit_lorenz_figures.py`: creates publication figures for the MIT Lorenz-type curves.
- `MIT/compute_mit_zonoid.py`: computes the 3-pathway empirical Lorenz zonoid from severity-level frequency vectors across Direct, Indirect, and Inferred pathways. The zonoid uses severity levels 1--5 as the empirical observations, so each zonoid has `2^5 = 32` subset points.
- `MIT/compute_mit_raw_pairwise_zonoid.py`: computes sampled pairwise empirical zonoids directly from raw incident-level severity vectors. Exact enumeration is infeasible at incident scale, so the script samples subsets across subset sizes.
- `MIT/results/`: aggregate MIT frequency tables, AIH scores, and curve points used by the app.
- `figures/`: generated PDF/PNG figures.
- `MIT/results/plots/`: corrected severity-level zonoid points, hull summaries, 3D pathway projections, pairwise projections, simplex projections, and three true pairwise pathway zonoids: Direct--Indirect, Direct--Inferred, and Indirect--Inferred. The clearest pairwise visualization is `mit_zonoid_pairwise_2d_boundary_panels.pdf`, which shows the bivariate zonoid boundaries without 3D perspective clutter.
- `requirements.txt`: minimal Streamlit Cloud runtime dependencies.

## Run the Streamlit app

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Regenerate analysis outputs

For local regeneration, install `matplotlib` and `scipy` as well because the figure and zonoid scripts use them:

```powershell
py -m pip install matplotlib scipy
py MIT\analyze_mit_ai_incidents.py --input MIT\input.csv
py MIT\generate_mit_lorenz_figures.py
py MIT\compute_mit_zonoid.py
py MIT\compute_mit_raw_pairwise_zonoid.py --input MIT\input.csv
```

The AIH calculation treats MIT severity ratings as ordinal levels from 0 to 5. It aggregates `(pathway, harm category, rating, frequency)`, computes cumulative frequency shares and normalized severity-rank points, and calculates AIH as the area under the ordered Lorenz-type curve. The zonoid calculation then uses ratings 1--5 as the empirical severity-level observations; rating 0 is treated as the no/lowest-harm code and is not part of the 1--5 severity-level zonoid. The script computes both the full 3-pathway zonoid and three bivariate pairwise zonoids, each with `2^5 = 32` subset points.

## Streamlit Cloud note

Streamlit Community Cloud chooses the Python version from the app's Advanced settings, not from `runtime.txt`. If dependency installation still selects Python 3.14 and fails, delete/redeploy the app or open Manage app -> Settings and select Python 3.11 or 3.12 in Advanced settings.