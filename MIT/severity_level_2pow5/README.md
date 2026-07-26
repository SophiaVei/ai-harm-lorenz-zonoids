# MIT severity-level pairwise Lorenz zonoid, 2^5 version

This folder is intentionally separate from the raw-observation zonoid outputs.

Here, `n = 5` because the five severity levels `1, 2, 3, 4, 5` are treated as the five grouped observations. For each harm category, the script first creates the requested frequency table:

`severity_level | direct | indirect | inferred`

For each pathway pair, these severity-level frequencies define five bivariate grouped observations. For example, Direct vs Indirect uses:

`severity level 1 -> (Direct frequency at level 1, Indirect frequency at level 1)`

The script then enumerates all `2^5 = 32` subsets, including the empty set. Each subset has coordinates:

`(subset size / 5, pathway A frequency share, pathway B frequency share)`

The six-panel plots show the univariate projections requested by the coauthors:

- Direct vs Indirect: Direct frequency share
- Direct vs Indirect: Indirect frequency share
- Direct vs Inferred: Direct frequency share
- Direct vs Inferred: Inferred frequency share
- Indirect vs Inferred: Indirect frequency share
- Indirect vs Inferred: Inferred frequency share

## Outputs

Frequency tables requested by the coauthors:

- `results/mit_severity_level_frequency_by_harm_category.xlsx`
- `results/mit_severity_level_frequency_by_harm_category.csv`

Pooled across all harm categories:

- `results/mit_pairwise_zonoid_2pow5_tables.xlsx`
- `results/mit_pairwise_zonoid_2pow5_points.csv`
- `results/mit_pairwise_zonoid_2pow5_univariate_points.csv`
- `results/mit_pairwise_zonoid_2pow5_univariate_datasets.xlsx`
- `results/mit_pairwise_zonoid_2pow5_summary.csv`
- `results/plots/mit_pairwise_zonoid_2pow5_univariate_boundary_panels.pdf`
- `results/plots/mit_pairwise_zonoid_2pow5_univariate_boundary_panels.png`

Separately for each harm category:

- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_tables.xlsx`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_points.csv`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_univariate_points.csv`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_univariate_datasets.xlsx`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_summary.csv`
- `results/by_harm_category/plots/*.pdf`
- `results/by_harm_category/plots/*.png`

Small example workbooks:

- `results/by_harm_category/mit_pairwise_zonoid_2pow5_physical_example.xlsx`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_privacy_example.xlsx`

## Interpreting subset labels

A label such as `{1}` is a singleton subset containing only severity level 1. A label such as `{1,3,4,5}` is a four-level subset containing severity levels 1, 3, 4, and 5. These labels appear because `2^5` means all possible subsets of the five severity-level observations. The plots label only singleton subsets as `s1`, `s2`, etc. to reduce visual clutter, but the Excel tables and CSV files include all subsets.

This is not the same object as the fully raw observation-level zonoid, where `n` would be the number of raw incident-harm pathway pairs.

## Concentration indices

The script also computes the empirical concentration indices requested from the paper formulas 4.1, 4.3, and 4.4. These are calculated on the severity-level frequency matrices used for the 2^5 construction. For each harm category, the main matrix has five rows for severity levels 1-5 and three columns for the Direct, Indirect, and Inferred pathway frequencies. Pairwise 5 x 2 matrices are included as supporting outputs because they correspond to the pairwise zonoid figures. Following the bounds added to the paper, formula 4.3 is used directly. Formula 4.4 is computed on column-normalized frequency shares, matching the Lorenz zonoid coordinates, and is normalized by the last upper bound in formula 4.6. Raw-count 4.4 values are retained only as audit columns in the full output.

Outputs:

- `results/mit_concentration_indices_4_1_4_3_4_4.xlsx`
- `results/mit_concentration_indices_4_1_4_3_4_4.csv`
- `results/plots/mit_concentration_indices_4_3_4_4_by_harm_category.pdf`
- `results/plots/mit_concentration_indices_4_3_4_4_by_harm_category.png`

Workbook sheets:

- `all_indices`: all pooled, by-category, pairwise, and three-pathway calculations.
- `three_pathway`: the 5 x 3 Direct-Indirect-Inferred calculations.
- `ranked_three_pathway`: harm categories ranked by formula 4.3.
- `recommended_4_3_4_4`: compact table with formula 4.3, normalized formula 4.4 on frequency shares, the 4.6 bound used for correction, and formula 4.1 as the absolute comparison.
- `pairwise`: the 5 x 2 pairwise calculations.

