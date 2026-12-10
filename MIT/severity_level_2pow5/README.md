# MIT severity-level Lorenz zonoids

## Input and subset coordinates

For each harm category, the analysis builds a frequency table with five rows
for severity levels 1–5 and three columns for Direct, Indirect, and Inferred.
The pairwise zonoids use two columns at a time. For example, the
Direct–Indirect pair treats the counts of Direct and Indirect ratings at level
1 as one bivariate observation.

Each of the 32 subsets, including the empty set, defines a point with three
coordinates:

```text
(subset size / 5, share of pathway A frequencies, share of pathway B frequencies)
```

Frequency shares use the total count for the corresponding pathway. A subset
such as `{1,3,4,5}` includes four severity levels. The marginal plots display
one pathway's frequency share against subset size divided by five. The pooled
six-panel figure shows both margins of each of the three pathway pairs.

## Concentration indices

The [paper](https://arxiv.org/abs/2609.16004v1) reports the absolute distance-Gini
(3.3), the relative distance-Gini (3.5), and the volume-Gini (3.6), normalized by
the last upper bound in (3.8). For each harm category, the main comparison uses
all three pathways. The normalized volume-Gini uses column-normalized pathway
frequency shares. The output also includes indices for each pathway pair.

The output filenames, columns, and workbook tabs retain the draft equation
numbers. Draft (4.1), (4.3), (4.4), and (4.6) correspond to preprint (3.3),
(3.5), (3.6), and (3.8), respectively.

## Outputs

| Output | Files |
| --- | --- |
| Severity frequencies by harm category | [CSV](results/mit_severity_level_frequency_by_harm_category.csv) · [Workbook](results/mit_severity_level_frequency_by_harm_category.xlsx) |
| Pooled zonoid points | [Points CSV](results/mit_pairwise_zonoid_2pow5_points.csv) · [Workbook](results/mit_pairwise_zonoid_2pow5_tables.xlsx) · [Marginal points](results/mit_pairwise_zonoid_2pow5_univariate_points.csv) · [Marginal workbook](results/mit_pairwise_zonoid_2pow5_univariate_datasets.xlsx) · [Plot PDF](results/plots/mit_pairwise_zonoid_2pow5_univariate_boundary_panels.pdf) |
| Zonoid points by category | [Points CSV](results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_points.csv) · [Workbook](results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_tables.xlsx) · [Marginal points](results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_univariate_points.csv) · [Marginal workbook](results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_univariate_datasets.xlsx) · [Plots](results/by_harm_category/plots) |
| Worked examples | [Physical](results/by_harm_category/mit_pairwise_zonoid_2pow5_physical_example.xlsx) · [Privacy](results/by_harm_category/mit_pairwise_zonoid_2pow5_privacy_example.xlsx) |
| Concentration indices | [CSV](results/mit_concentration_indices_4_1_4_3_4_4.csv) · [Workbook](results/mit_concentration_indices_4_1_4_3_4_4.xlsx) · [Plot PDF](results/plots/mit_concentration_indices_4_3_4_4_by_harm_category.pdf) |

In the concentration workbook, start with `recommended_4_3_4_4` for the
three-pathway comparison by harm category. The `three_pathway` and
`ranked_three_pathway` sheets show the full three-pathway calculations.
The `pairwise` sheet covers two-pathway comparisons and `all_indices` includes
pooled and per-category calculations.
