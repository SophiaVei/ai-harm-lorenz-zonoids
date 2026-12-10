# Measuring AI Harms with Multidimensional Lorenz Zonoids

Replication code, results, and a Streamlit dashboard for the empirical study by
Paolo Giudici, José María Sarabia, and Sofia Vei (2026).
[Read the paper on arXiv](https://arxiv.org/abs/2609.16004).

## Data and method

The study uses the 10 June 2026 export of the MIT AI Incident Tracker,
containing 1,498 incident records. It covers ten harm categories across three
severity pathways: Direct, Indirect, and Inferred.

1. **Pathway-specific AIH.** Compute ordinal AIH separately for each harm
   category and pathway over the full recorded rating scale (0–5).
2. **Lorenz zonoids and concentration indices.** Group positive ratings
   (1–5) by severity level and count how often each occurs in each pathway.
   The pairwise zonoids enumerate the 32 subsets of the five severity levels.
   The category-level Gini comparison uses all three pathway frequency columns
   to compute the relative distance-Gini and normalized volume-Gini.

## Key results

### Ordinal severity by pathway

![Three panels of ordered Lorenz-type curves for Direct, Indirect, and Inferred severity ratings](figures/mit_lorenz_pathways_combined.png)

Malicious Content has the highest Direct AIH score. The curves show how
ordinal severity ratings are distributed within each pathway.
[Vector PDF](figures/mit_lorenz_pathways_combined.pdf) ·
[AIH scores by harm category and pathway](MIT/results/mit_aih_by_harm_category.csv)

### Pooled marginal Lorenz zonoids

<img src="MIT/severity_level_2pow5/results/plots/mit_pairwise_zonoid_2pow5_univariate_boundary_panels.png" alt="Six panels of pooled marginal Lorenz zonoids, two per pathway pair" width="640">

Each row shows the two margins of one pathway pair, pooling counts across all
harm categories. The horizontal axis is the fraction of severity levels in a
subset. The vertical axis is the share of the pathway's positive ratings that
fall in those levels.
[Vector PDF](MIT/severity_level_2pow5/results/plots/mit_pairwise_zonoid_2pow5_univariate_boundary_panels.pdf) ·
[Harm-category projections](MIT/severity_level_2pow5/results/by_harm_category/plots) ·
[Severity-frequency table](MIT/severity_level_2pow5/results/mit_severity_level_frequency_by_harm_category.csv)

### Multivariate concentration by harm category

![Horizontal bar charts of the relative distance-Gini and normalized volume-Gini for ten harm categories](MIT/severity_level_2pow5/results/plots/mit_concentration_indices_4_3_4_4_by_harm_category.png)

Environmental and Infrastructure harms score highest on both indices,
followed by Property, Physical, and Democracy. These rankings describe
concentration in the joint severity-frequency distributions across pathways.
AIH provides a complementary view of the severity ordering within individual
pathways.
[Vector PDF](MIT/severity_level_2pow5/results/plots/mit_concentration_indices_4_3_4_4_by_harm_category.pdf) ·
[Index workbook](MIT/severity_level_2pow5/results/mit_concentration_indices_4_1_4_3_4_4.xlsx)

See the [severity-level analysis guide](MIT/severity_level_2pow5/README.md)
for the subset coordinates and an inventory of the outputs.

## Run the dashboard

From the repository root, install the dependencies and start Streamlit with
Python 3.11 or 3.12. The two tabs use the aggregate tables included here.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Reproduce the analysis

Obtain the 10 June 2026 export of the MIT AI Incident Tracker and place it
at `MIT/input.csv`, which Git ignores. The repository ships the aggregate
results so they can be inspected without access to the export.

```bash
python -m pip install -r requirements.txt
python -m pip install numpy matplotlib openpyxl
python MIT/analyze_mit_ai_incidents.py --input MIT/input.csv
python MIT/generate_mit_lorenz_figures.py
python MIT/severity_level_2pow5/scripts/compute_mit_pairwise_zonoid_2pow5.py --input MIT/input.csv
```

The scripts write AIH tables to `MIT/results/`, generated AIH figures to
`MIT/`, and zonoid and concentration outputs to
`MIT/severity_level_2pow5/results/`.

## Citation

```bibtex
@misc{giudici2026lorenzzonoids,
  title         = {Measuring {AI} Harms with Multidimensional {Lorenz} Zonoids},
  author        = {Giudici, Paolo and Sarabia, Jos{\'e} Mar{\'i}a and Vei, Sofia},
  year          = {2026},
  eprint        = {2609.16004},
  archivePrefix = {arXiv},
  doi           = {10.48550/arXiv.2609.16004}
}
```
