#!/usr/bin/env python3
"""Approximate pairwise empirical Lorenz zonoids from raw MIT incident severities.

This script uses the raw MIT export. For each pair of pathways, observations are
incident-level severity vectors rather than severity-level frequency aggregates.
For example, for Direct vs Indirect and one harm category:

    x_i = (Direct severity of incident i, Indirect severity of incident i).

The exact empirical zonoid would require all 2^n subsets. With n=1498 per harm
category, exact enumeration is infeasible, so this script samples subsets across
subset sizes and saves the approximating zonoid points and pathway-share hulls.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull, QhullError


HARM_DIMENSIONS = [
    "Physical",
    "Infrastructure",
    "Property",
    "Financial",
    "Environmental",
    "Malicious_Content",
    "Differential_Treatment",
    "Civil_Rights",
    "Democracy",
    "Privacy",
]
PATHWAY_PAIRS = [("Direct", "Indirect"), ("Direct", "Inferred"), ("Indirect", "Inferred")]
LABELS = {dim: dim.replace("_", " ") for dim in HARM_DIMENSIONS}


def load_raw_vectors(input_csv: Path) -> pd.DataFrame:
    usecols = []
    for dim in HARM_DIMENSIONS:
        for pathway in ["Direct", "Indirect", "Inferred"]:
            usecols.append(f"{dim}_Severity_{pathway}")
    df = pd.read_csv(input_csv, usecols=usecols)

    rows = []
    for dim in HARM_DIMENSIONS:
        cols = {pathway: f"{dim}_Severity_{pathway}" for pathway in ["Direct", "Indirect", "Inferred"]}
        tmp = df[list(cols.values())].rename(columns={v: k for k, v in cols.items()})
        tmp = tmp.apply(pd.to_numeric, errors="coerce").fillna(0)
        tmp.insert(0, "harm_category", LABELS[dim])
        rows.append(tmp)
    return pd.concat(rows, ignore_index=True)


def sample_zonoid_points(
    values: np.ndarray,
    label: str,
    pair: tuple[str, str],
    rng: np.random.Generator,
    samples_per_size: int,
) -> pd.DataFrame:
    values = values.astype(float)
    totals = values.sum(axis=0)
    nonzero = totals > 0
    if not np.all(nonzero):
        raise ValueError(f"Zero total severity for {label}, pair {pair}")

    n = len(values)
    rows = [
        {
            "zonoid_label": label,
            "pathway_x": pair[0],
            "pathway_y": pair[1],
            "subset_size": 0,
            "population_share": 0.0,
            "x_share": 0.0,
            "y_share": 0.0,
            "sample_type": "empty",
        },
        {
            "zonoid_label": label,
            "pathway_x": pair[0],
            "pathway_y": pair[1],
            "subset_size": n,
            "population_share": 1.0,
            "x_share": 1.0,
            "y_share": 1.0,
            "sample_type": "full",
        },
    ]

    # Add all singleton severity vectors when feasible; this anchors the low-k edge.
    singleton_limit = min(n, 2500)
    singleton_indices = np.arange(n) if n <= singleton_limit else rng.choice(n, size=singleton_limit, replace=False)
    for idx in singleton_indices:
        shares = values[idx] / totals
        rows.append(
            {
                "zonoid_label": label,
                "pathway_x": pair[0],
                "pathway_y": pair[1],
                "subset_size": 1,
                "population_share": 1 / n,
                "x_share": shares[0],
                "y_share": shares[1],
                "sample_type": "singleton" if n <= singleton_limit else "singleton_sample",
            }
        )

    small_sizes = np.arange(1, min(n, 8) + 1)
    large_sizes = n - small_sizes
    grid_sizes = np.unique(np.rint(np.linspace(1, n - 1, 80)).astype(int))
    subset_sizes = np.unique(np.concatenate([small_sizes, large_sizes, grid_sizes]))
    subset_sizes = subset_sizes[(subset_sizes > 0) & (subset_sizes < n)]

    for subset_size in subset_sizes:
        if subset_size == 1 and n <= singleton_limit:
            continue
        draws = samples_per_size
        if subset_size <= 3 or subset_size >= n - 3:
            draws = max(samples_per_size, 200)
        for _ in range(draws):
            idx = rng.choice(n, size=int(subset_size), replace=False)
            shares = values[idx].sum(axis=0) / totals
            rows.append(
                {
                    "zonoid_label": label,
                    "pathway_x": pair[0],
                    "pathway_y": pair[1],
                    "subset_size": int(subset_size),
                    "population_share": float(subset_size / n),
                    "x_share": shares[0],
                    "y_share": shares[1],
                    "sample_type": "sampled_subset",
                }
            )
    return pd.DataFrame(rows)


def plot_pair_pathway_share_hulls(points: pd.DataFrame, output_dir: Path, label: str) -> None:
    pairs = PATHWAY_PAIRS
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.8))

    for ax, pair in zip(axes, pairs):
        subset = points[(points["pathway_x"] == pair[0]) & (points["pathway_y"] == pair[1])]
        coords = subset[["x_share", "y_share"]].to_numpy()
        try:
            hull = ConvexHull(coords)
        except QhullError:
            hull = None
        if hull is not None:
            hull_coords = coords[hull.vertices]
            hull_coords = np.vstack([hull_coords, hull_coords[0]])
            ax.fill(hull_coords[:, 0], hull_coords[:, 1], color="#4C78A8", alpha=0.18)
            ax.plot(hull_coords[:, 0], hull_coords[:, 1], color="#111827", linewidth=2.0)

        ax.scatter(
            subset["x_share"],
            subset["y_share"],
            color="#4C78A8",
            s=9,
            alpha=0.35,
            linewidth=0,
        )
        ax.set_xlabel(f"{pair[0]} Severity Share", fontsize=12, fontweight="bold")
        ax.set_ylabel(f"{pair[1]} Severity Share", fontsize=12, fontweight="bold")
        ax.set_title(f"{pair[0]} vs {pair[1]}", fontsize=13, fontweight="bold")
        ax.grid(True, color="#E5E7EB", linewidth=0.8)
        ax.tick_params(labelsize=10)

    fig.suptitle(f"Raw MIT Pairwise Zonoid Projections: {label}", fontsize=17, fontweight="bold", y=0.995)
    fig.tight_layout()
    safe = label.lower().replace(" ", "_").replace("&", "and")
    fig.savefig(output_dir / f"mit_raw_pairwise_zonoid_{safe}_pathway_share_hulls.pdf", bbox_inches="tight")
    fig.savefig(output_dir / f"mit_raw_pairwise_zonoid_{safe}_pathway_share_hulls.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def summarize_points(points: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (label, x_path, y_path), group in points.groupby(["zonoid_label", "pathway_x", "pathway_y"]):
        coords = group[["population_share", "x_share", "y_share"]].to_numpy()
        share_coords = group[["x_share", "y_share"]].to_numpy()
        row = {
            "zonoid_label": label,
            "pathway_x": x_path,
            "pathway_y": y_path,
            "n_sampled_points": len(group),
            "min_population_share": group["population_share"].min(),
            "max_population_share": group["population_share"].max(),
        }
        try:
            hull3 = ConvexHull(coords)
            row["sampled_3d_hull_volume"] = hull3.volume
            row["sampled_3d_hull_vertices"] = len(hull3.vertices)
        except QhullError:
            row["sampled_3d_hull_volume"] = np.nan
            row["sampled_3d_hull_vertices"] = np.nan
        try:
            hull2 = ConvexHull(share_coords)
            row["pathway_share_hull_area"] = hull2.volume
            row["pathway_share_hull_vertices"] = len(hull2.vertices)
        except QhullError:
            row["pathway_share_hull_area"] = np.nan
            row["pathway_share_hull_vertices"] = np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv"),
        help="Path to a local raw MIT AI Incident Tracker export. The raw CSV is not committed.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "results" / "plots" / "raw_pairwise",
        help="Directory for raw-data pairwise zonoid outputs.",
    )
    parser.add_argument("--samples-per-size", type=int, default=50)
    parser.add_argument("--seed", type=int, default=20260722)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    raw = load_raw_vectors(args.input)
    rng = np.random.default_rng(args.seed)

    all_outputs = []
    raw_inputs = []
    datasets = [("All harm categories", raw)] + [(label, data) for label, data in raw.groupby("harm_category")]
    for label, data in datasets:
        pair_points = []
        for pair in PATHWAY_PAIRS:
            matrix = data[list(pair)].to_numpy(dtype=float)
            matrix = matrix[(matrix[:, 0] > 0) | (matrix[:, 1] > 0)]
            points = sample_zonoid_points(matrix, label, pair, rng, args.samples_per_size)
            pair_points.append(points)
        label_points = pd.concat(pair_points, ignore_index=True)
        all_outputs.append(label_points)
        plot_pair_pathway_share_hulls(label_points, args.output_dir, label)

        input_long = data.copy()
        input_long.insert(0, "zonoid_label", label)
        raw_inputs.append(input_long.groupby("harm_category", dropna=False)[["Direct", "Indirect", "Inferred"]].agg(["count", "sum", "mean"]))

    points_df = pd.concat(all_outputs, ignore_index=True)
    points_df.to_csv(args.output_dir / "mit_raw_pairwise_zonoid_sampled_points.csv", index=False)
    summarize_points(points_df).to_csv(args.output_dir / "mit_raw_pairwise_zonoid_summary.csv", index=False)

    raw_summary = raw.groupby("harm_category")[["Direct", "Indirect", "Inferred"]].agg(["count", "sum", "mean"])
    raw_summary.to_csv(args.output_dir / "mit_raw_pairwise_input_summary.csv")

    print(f"Wrote raw-data pairwise zonoid outputs to {args.output_dir}")
    print(f"Input observations: {len(raw)} aggregate incident-harm rows before pairwise (0,0) filtering; {raw['harm_category'].nunique()} harm categories.")


if __name__ == "__main__":
    main()

