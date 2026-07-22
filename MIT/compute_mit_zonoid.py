#!/usr/bin/env python3
"""Compute and plot the 3-pathway empirical Lorenz zonoid for MIT AIH.

Following the empirical Lorenz zonoid construction in the ComputeZonoid paper,
we treat each harm category as one observation with three coordinates:
Direct AIH, Indirect AIH, and Inferred AIH. For every subset G of harm
categories, the zonoid point is

    (|G|/n, sum_G Direct / sum_all Direct,
            sum_G Indirect / sum_all Indirect,
            sum_G Inferred / sum_all Inferred).

For p=3, the full zonoid lives in R^4. The script saves all 4D points and
creates 3D/projection plots for visualization.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.spatial import ConvexHull


RESULTS_DIR = Path(__file__).resolve().parent / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
PATHWAYS = ["Direct", "Indirect", "Inferred"]


def load_pathway_matrix() -> pd.DataFrame:
    metrics = pd.read_csv(RESULTS_DIR / "mit_aih_by_harm_category.csv")
    matrix = metrics.pivot(index="harm_category", columns="pathway", values="AIH")
    matrix = matrix[PATHWAYS]
    return matrix.sort_values("Direct", ascending=False)


def compute_zonoid_points(matrix: pd.DataFrame) -> pd.DataFrame:
    values = matrix.to_numpy(dtype=float)
    categories = matrix.index.to_list()
    n = len(categories)
    totals = values.sum(axis=0)

    rows = []
    for k in range(n + 1):
        for subset in combinations(range(n), k):
            if k == 0:
                shares = np.zeros(len(PATHWAYS))
            else:
                shares = values[list(subset)].sum(axis=0) / totals
            rows.append(
                {
                    "subset_size": k,
                    "population_share": k / n,
                    "direct_share": shares[0],
                    "indirect_share": shares[1],
                    "inferred_share": shares[2],
                    "harm_categories": "; ".join(categories[i] for i in subset),
                }
            )
    return pd.DataFrame(rows)


def save_hull_vertices(points: pd.DataFrame) -> None:
    coords_4d = points[["population_share", "direct_share", "indirect_share", "inferred_share"]].to_numpy()
    hull_4d = ConvexHull(coords_4d)
    vertices = points.iloc[np.sort(hull_4d.vertices)].copy()
    vertices.to_csv(PLOTS_DIR / "mit_zonoid_hull_vertices_4d.csv", index=False)

    pd.Series(
        {
            "n_harm_categories": int(points["subset_size"].max()),
            "n_zonoid_points": len(points),
            "n_4d_hull_vertices": len(hull_4d.vertices),
            "n_4d_hull_facets": len(hull_4d.simplices),
            "4d_hull_volume": float(hull_4d.volume),
        }
    ).to_csv(PLOTS_DIR / "mit_zonoid_summary.csv", header=["value"])


def plot_3d_pathway_projection(points: pd.DataFrame, matrix: pd.DataFrame) -> None:
    coords = points[["direct_share", "indirect_share", "inferred_share"]].to_numpy()
    hull = ConvexHull(coords)

    fig = plt.figure(figsize=(11.5, 9.0))
    ax = fig.add_subplot(111, projection="3d")

    poly = Poly3DCollection(
        [coords[simplex] for simplex in hull.simplices],
        alpha=0.16,
        facecolor="#4C78A8",
        edgecolor="#1F2937",
        linewidth=0.35,
    )
    ax.add_collection3d(poly)

    scatter = ax.scatter(
        points["direct_share"],
        points["indirect_share"],
        points["inferred_share"],
        c=points["population_share"],
        cmap="viridis",
        s=16,
        alpha=0.72,
    )

    singleton_points = points[points["subset_size"] == 1]
    ax.scatter(
        singleton_points["direct_share"],
        singleton_points["indirect_share"],
        singleton_points["inferred_share"],
        color="#D62728",
        s=46,
        label="Single harm category subsets",
        depthshade=False,
    )

    ax.set_xlabel("Direct AIH Share", fontsize=13, labelpad=10)
    ax.set_ylabel("Indirect AIH Share", fontsize=13, labelpad=10)
    ax.set_zlabel("Inferred AIH Share", fontsize=13, labelpad=10)
    ax.set_title("MIT 3-Pathway Lorenz Zonoid Projection", fontsize=16, fontweight="bold", pad=18)
    ax.tick_params(axis="both", labelsize=10)
    ax.view_init(elev=24, azim=42)

    cbar = fig.colorbar(scatter, ax=ax, shrink=0.72, pad=0.10)
    cbar.set_label("Population Share", fontsize=12)
    ax.legend(frameon=False, loc="upper left", fontsize=11)

    fig.savefig(PLOTS_DIR / "mit_zonoid_3d_pathway_projection.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / "mit_zonoid_3d_pathway_projection.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_pairwise_projections(points: pd.DataFrame) -> None:
    plot_specs = [
        ("population_share", "direct_share", "Population Share", "Direct AIH Share"),
        ("population_share", "indirect_share", "Population Share", "Indirect AIH Share"),
        ("population_share", "inferred_share", "Population Share", "Inferred AIH Share"),
        ("direct_share", "indirect_share", "Direct AIH Share", "Indirect AIH Share"),
        ("direct_share", "inferred_share", "Direct AIH Share", "Inferred AIH Share"),
        ("indirect_share", "inferred_share", "Indirect AIH Share", "Inferred AIH Share"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(16, 9.5))
    for ax, (x_col, y_col, x_label, y_label) in zip(axes.ravel(), plot_specs):
        x = points[x_col].to_numpy()
        y = points[y_col].to_numpy()
        coords = np.column_stack([x, y])
        hull = ConvexHull(coords)
        hull_coords = coords[hull.vertices]
        hull_coords = np.vstack([hull_coords, hull_coords[0]])

        ax.scatter(x, y, c=points["population_share"], cmap="viridis", s=9, alpha=0.58)
        ax.plot(hull_coords[:, 0], hull_coords[:, 1], color="#111827", linewidth=1.6)
        ax.set_xlabel(x_label, fontsize=12, fontweight="bold")
        ax.set_ylabel(y_label, fontsize=12, fontweight="bold")
        ax.grid(True, color="#E5E7EB", linewidth=0.8)
        ax.tick_params(labelsize=10)

    fig.suptitle("MIT Lorenz Zonoid Pairwise Projections", fontsize=18, fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_projections.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_projections.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    matrix = load_pathway_matrix()
    points = compute_zonoid_points(matrix)

    matrix.to_csv(PLOTS_DIR / "mit_zonoid_input_aih_matrix.csv")
    points.to_csv(PLOTS_DIR / "mit_zonoid_points_4d.csv", index=False)
    save_hull_vertices(points)
    plot_3d_pathway_projection(points, matrix)
    plot_pairwise_projections(points)

    print(f"Wrote zonoid outputs to {PLOTS_DIR}")
    print(f"Computed {len(points)} zonoid subset points from {len(matrix)} harm categories.")


if __name__ == "__main__":
    main()