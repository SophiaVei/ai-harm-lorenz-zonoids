# MIT severity-level pairwise Lorenz zonoid, 2^5 version

This folder is intentionally separate from the raw-observation zonoid outputs.

Here, `n = 5` because the five severity levels `1, 2, 3, 4, 5` are treated as the five grouped observations. For each pathway pair, the script counts how often each severity level appears in each pathway across the raw MIT incident-harm severity columns. This gives five bivariate grouped observations per pathway pair, for example:

`severity level 1 -> (Direct frequency at level 1, Indirect frequency at level 1)`

The script then enumerates all `2^5 = 32` subsets, including the empty set. The non-empty rows mirror the structure of Table 1 in the methodology paper.

This is not the same object as the fully raw observation-level zonoid, where `n` would be the number of raw incident-harm pathway pairs.
