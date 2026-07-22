# MIT severity-level pairwise Lorenz zonoid, 2^5 version

This folder is intentionally separate from the raw-observation zonoid outputs.

Here, `n = 5` because the five severity levels `1, 2, 3, 4, 5` are treated as the five grouped observations. For each pathway pair, the script counts how often each severity level appears in each pathway across the raw MIT severity columns. This gives five bivariate grouped observations per pathway pair, for example:

`severity level 1 -> (Direct frequency at level 1, Indirect frequency at level 1)`

The script then enumerates all `2^5 = 32` subsets, including the empty set. The non-empty rows mirror the structure of Table 1 in the methodology paper.

## Outputs

Pooled across all harm categories:

- `results/mit_pairwise_zonoid_2pow5_tables.xlsx`
- `results/mit_pairwise_zonoid_2pow5_points.csv`
- `results/mit_pairwise_zonoid_2pow5_summary.csv`
- `results/plots/mit_pairwise_zonoid_2pow5_boundary_panels.pdf`
- `results/plots/mit_pairwise_zonoid_2pow5_boundary_panels.png`

Separately for each harm category:

- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_tables.xlsx`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_points.csv`
- `results/by_harm_category/mit_pairwise_zonoid_2pow5_by_harm_category_summary.csv`
- `results/by_harm_category/plots/*.pdf`
- `results/by_harm_category/plots/*.png`

## Interpreting subset labels

A label such as `{1}` is a singleton subset containing only severity level 1. A label such as `{1,3,4,5}` is a four-level subset containing severity levels 1, 3, 4, and 5. These labels appear because `2^5` means all possible subsets of the five severity-level observations. The plots label only singleton subsets to reduce visual clutter, but the Excel tables and CSV files include all subsets.

This is not the same object as the fully raw observation-level zonoid, where `n` would be the number of raw incident-harm pathway pairs.
