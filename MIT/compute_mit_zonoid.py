#!/usr/bin/env python3
"""Compute 3-pathway empirical Lorenz zonoids for MIT severity levels.

The empirical Lorenz zonoid construction uses n observations in p dimensions and
forms all 2^n subset points. For the MIT ordinal analysis, p=3 corresponds to
the Direct, Indirect, and Inferred pathways. The observations are the ordered
severity levels 1--5, not the ten harm categories. Thus each harm category has
n=5 observations and 2^5=32 zonoid subset points.

For each harm category h and severity level k, we use

    x_k = (freq_{Direct,h,k}, freq_{Indirect,h,k}, freq_{Inferred,h,k}).

The script also computes an aggregate zonoid after summing frequencies across
all harm categories at each severity level.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Polygon
from scipy.spatial import ConvexHull, QhullError


RESULTS_DIR = Path(__file__).resolve().parent / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
PATHWAYS = ["Direct", "Indirect", "Inferred"]
SEVERITY_LEVELS = [1, 2, 3, 4, 5]
SHARE_COLUMNS = ["direct_share", "indirect_share", "inferred_share"]


def load_frequency_table() -> pd.DataFrame:
    freq = pd.read_csv(RESULTS_DIR / "mit_harm_category_rating_frequencies.csv")
    freq = freq[freq["rating"].isin(SEVERITY_LEVELS)].copy()
    return freq


def make_matrix(freq: pd.DataFrame, harm_category: str | None = None) -> pd.DataFrame:
    data = freq if harm_category is None else freq[freq["harm_category"] == harm_category]
    grouped = (
        data.groupby(["rating", "pathway"], as_index=False)["freq"]
        .sum()
        .pivot(index="rating", columns="pathway", values="freq")
        .reindex(SEVERITY_LEVELS, fill_value=0)
        .fillna(0)
    )
    return grouped[PATHWAYS].astype(float)


def compute_zonoid_points(matrix: pd.DataFrame, label: str) -> pd.DataFrame:
    values = matrix.to_numpy(dtype=float)
    n = len(matrix)
    totals = values.sum(axis=0)
    if np.any(totals <= 0):
        raise ValueError(f"Cannot compute zonoid for {label}: one pathway has zero total frequency.")

    rows = []
    ratings = matrix.index.to_list()
    for subset_size in range(n + 1):
        for subset in combinations(range(n), subset_size):
            if subset_size == 0:
                shares = np.zeros(len(PATHWAYS))
            else:
                shares = values[list(subset)].sum(axis=0) / totals
            rows.append(
                {
                    "zonoid_label": label,
                    "subset_size": subset_size,
                    "population_share": subset_size / n,
                    "direct_share": shares[0],
                    "indirect_share": shares[1],
                    "inferred_share": shares[2],
                    "severity_levels": "; ".join(str(ratings[i]) for i in subset),
                }
            )
    return pd.DataFrame(rows)


def convex_hull_summary(points: pd.DataFrame) -> dict[str, float | int | str]:
    coords_4d = points[["population_share", *SHARE_COLUMNS]].to_numpy()
    summary: dict[str, float | int | str] = {
        "n_severity_levels": len(SEVERITY_LEVELS),
        "n_zonoid_points": len(points),
    }
    try:
        hull_4d = ConvexHull(coords_4d)
    except QhullError as exc:
        summary.update(
            {
                "n_4d_hull_vertices": np.nan,
                "n_4d_hull_facets": np.nan,
                "4d_hull_volume": np.nan,
                "hull_status": f"not full-dimensional: {str(exc).splitlines()[0]}",
            }
        )
    else:
        summary.update(
            {
                "n_4d_hull_vertices": int(len(hull_4d.vertices)),
                "n_4d_hull_facets": int(len(hull_4d.simplices)),
                "4d_hull_volume": float(hull_4d.volume),
                "hull_status": "ok",
            }
        )
    return summary


def set_tight_axis_limits_3d(ax: plt.Axes, coords: np.ndarray, pad_fraction: float = 0.12) -> None:
    mins = coords.min(axis=0)
    maxs = coords.max(axis=0)
    spans = np.maximum(maxs - mins, 1e-6)
    pads = spans * pad_fraction
    ax.set_xlim(mins[0] - pads[0], maxs[0] + pads[0])
    ax.set_ylim(mins[1] - pads[1], maxs[1] + pads[1])
    ax.set_zlim(mins[2] - pads[2], maxs[2] + pads[2])


def plot_3d_pathway_projection(points: pd.DataFrame, output_prefix: str, title: str) -> None:
    coords = points[SHARE_COLUMNS].to_numpy()

    fig = plt.figure(figsize=(12.5, 9.5))
    ax = fig.add_subplot(111, projection="3d")

    try:
        hull = ConvexHull(coords)
    except QhullError:
        hull = None
    if hull is not None:
        poly = Poly3DCollection(
            [coords[simplex] for simplex in hull.simplices],
            alpha=0.24,
            facecolor="#4C78A8",
            edgecolor="#1F2937",
            linewidth=0.70,
        )
        ax.add_collection3d(poly)

    scatter = ax.scatter(
        points["direct_share"],
        points["indirect_share"],
        points["inferred_share"],
        c=points["population_share"],
        cmap="viridis",
        s=86,
        alpha=0.92,
        edgecolor="#111827",
        linewidth=0.35,
        depthshade=False,
    )

    singletons = points[points["subset_size"] == 1]
    for _, row in singletons.iterrows():
        ax.text(
            row["direct_share"],
            row["indirect_share"],
            row["inferred_share"],
            f"  severity {row['severity_levels']}",
            fontsize=11,
            fontweight="bold",
        )

    set_tight_axis_limits_3d(ax, coords)
    ax.set_xlabel("Direct Frequency Share", fontsize=14, fontweight="bold", labelpad=12)
    ax.set_ylabel("Indirect Frequency Share", fontsize=14, fontweight="bold", labelpad=12)
    ax.set_zlabel("Inferred Frequency Share", fontsize=14, fontweight="bold", labelpad=12)
    ax.set_title(title, fontsize=17, fontweight="bold", pad=18)
    ax.tick_params(axis="both", labelsize=11)
    ax.view_init(elev=24, azim=42)
    ax.grid(True)

    cbar = fig.colorbar(scatter, ax=ax, shrink=0.72, pad=0.10)
    cbar.set_label("Population Share of Severity Levels", fontsize=13, fontweight="bold")
    cbar.ax.tick_params(labelsize=11)

    fig.savefig(PLOTS_DIR / f"{output_prefix}_3d_pathway_projection.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / f"{output_prefix}_3d_pathway_projection.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def set_tight_axis_limits_2d(ax: plt.Axes, coords: np.ndarray, pad_fraction: float = 0.08) -> None:
    mins = coords.min(axis=0)
    maxs = coords.max(axis=0)
    spans = np.maximum(maxs - mins, 1e-6)
    pads = spans * pad_fraction
    ax.set_xlim(mins[0] - pads[0], maxs[0] + pads[0])
    ax.set_ylim(mins[1] - pads[1], maxs[1] + pads[1])


def ternary_coordinates(shares: pd.DataFrame) -> np.ndarray:
    values = shares[SHARE_COLUMNS].to_numpy(dtype=float)
    totals = values.sum(axis=1, keepdims=True)
    totals[totals == 0] = 1.0
    normalized = values / totals
    direct = normalized[:, 0]
    indirect = normalized[:, 1]
    inferred = normalized[:, 2]
    x = indirect + 0.5 * inferred
    y = (np.sqrt(3) / 2) * inferred
    return np.column_stack([x, y])


def plot_simplex_projection(points: pd.DataFrame, output_prefix: str, title: str) -> None:
    nonzero = points[points["subset_size"] > 0].copy()
    coords = ternary_coordinates(nonzero)

    fig, ax = plt.subplots(figsize=(10.5, 9.0))
    triangle = np.array([[0, 0], [1, 0], [0.5, np.sqrt(3) / 2]])
    ax.add_patch(Polygon(triangle, fill=False, edgecolor="#111827", linewidth=2.0))

    scatter = ax.scatter(
        coords[:, 0],
        coords[:, 1],
        c=nonzero["population_share"],
        cmap="viridis",
        s=95,
        edgecolor="#111827",
        linewidth=0.35,
        alpha=0.92,
    )

    singletons = nonzero[nonzero["subset_size"] == 1]
    singleton_coords = ternary_coordinates(singletons)
    for (x, y), (_, row) in zip(singleton_coords, singletons.iterrows()):
        ax.text(x + 0.012, y + 0.012, f"severity {row['severity_levels']}", fontsize=11, fontweight="bold")

    ax.text(-0.04, -0.04, "Direct", fontsize=13, fontweight="bold", ha="right", va="top")
    ax.text(1.04, -0.04, "Indirect", fontsize=13, fontweight="bold", ha="left", va="top")
    ax.text(0.5, np.sqrt(3) / 2 + 0.04, "Inferred", fontsize=13, fontweight="bold", ha="center", va="bottom")
    ax.set_title(title, fontsize=17, fontweight="bold", pad=16)
    ax.set_aspect("equal")
    ax.axis("off")

    cbar = fig.colorbar(scatter, ax=ax, shrink=0.78, pad=0.04)
    cbar.set_label("Population Share of Severity Levels", fontsize=13, fontweight="bold")
    cbar.ax.tick_params(labelsize=11)

    fig.savefig(PLOTS_DIR / f"{output_prefix}_simplex_projection.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / f"{output_prefix}_simplex_projection.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_pairwise_projections(points: pd.DataFrame, output_prefix: str, title: str) -> None:
    plot_specs = [
        ("population_share", "direct_share", "Population Share", "Direct Frequency Share"),
        ("population_share", "indirect_share", "Population Share", "Indirect Frequency Share"),
        ("population_share", "inferred_share", "Population Share", "Inferred Frequency Share"),
        ("direct_share", "indirect_share", "Direct Frequency Share", "Indirect Frequency Share"),
        ("direct_share", "inferred_share", "Direct Frequency Share", "Inferred Frequency Share"),
        ("indirect_share", "inferred_share", "Indirect Frequency Share", "Inferred Frequency Share"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(16, 9.5))
    for ax, (x_col, y_col, x_label, y_label) in zip(axes.ravel(), plot_specs):
        coords = points[[x_col, y_col]].to_numpy()
        ax.scatter(coords[:, 0], coords[:, 1], c=points["population_share"], cmap="viridis", s=26, alpha=0.78)
        try:
            hull = ConvexHull(coords)
        except QhullError:
            hull = None
        if hull is not None:
            hull_coords = coords[hull.vertices]
            hull_coords = np.vstack([hull_coords, hull_coords[0]])
            ax.plot(hull_coords[:, 0], hull_coords[:, 1], color="#111827", linewidth=1.8)
        set_tight_axis_limits_2d(ax, coords)
        ax.set_xlabel(x_label, fontsize=12, fontweight="bold")
        ax.set_ylabel(y_label, fontsize=12, fontweight="bold")
        ax.grid(True, color="#E5E7EB", linewidth=0.8)
        ax.tick_params(labelsize=10)

    fig.suptitle(title, fontsize=18, fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / f"{output_prefix}_pairwise_projections.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / f"{output_prefix}_pairwise_projections.png", dpi=300, bbox_inches="tight")
    plt.close(fig)



def compute_pairwise_zonoid_points(matrix: pd.DataFrame, pathway_pair: tuple[str, str], label: str) -> pd.DataFrame:
    values = matrix[list(pathway_pair)].to_numpy(dtype=float)
    n = len(matrix)
    totals = values.sum(axis=0)
    if np.any(totals <= 0):
        raise ValueError(f"Cannot compute pairwise zonoid for {label} {pathway_pair}: zero total frequency.")

    rows = []
    ratings = matrix.index.to_list()
    for subset_size in range(n + 1):
        for subset in combinations(range(n), subset_size):
            if subset_size == 0:
                shares = np.zeros(2)
            else:
                shares = values[list(subset)].sum(axis=0) / totals
            rows.append(
                {
                    "zonoid_label": label,
                    "pathway_x": pathway_pair[0],
                    "pathway_y": pathway_pair[1],
                    "subset_size": subset_size,
                    "population_share": subset_size / n,
                    "x_share": shares[0],
                    "y_share": shares[1],
                    "severity_levels": "; ".join(str(ratings[i]) for i in subset),
                }
            )
    return pd.DataFrame(rows)


def pairwise_hull_summary(points: pd.DataFrame) -> dict[str, float | int | str]:
    coords_3d = points[["population_share", "x_share", "y_share"]].to_numpy()
    summary: dict[str, float | int | str] = {
        "n_severity_levels": len(SEVERITY_LEVELS),
        "n_zonoid_points": len(points),
    }
    try:
        hull_3d = ConvexHull(coords_3d)
    except QhullError as exc:
        summary.update(
            {
                "n_3d_hull_vertices": np.nan,
                "n_3d_hull_facets": np.nan,
                "3d_hull_volume": np.nan,
                "hull_status": f"not full-dimensional: {str(exc).splitlines()[0]}",
            }
        )
    else:
        summary.update(
            {
                "n_3d_hull_vertices": int(len(hull_3d.vertices)),
                "n_3d_hull_facets": int(len(hull_3d.simplices)),
                "3d_hull_volume": float(hull_3d.volume),
                "hull_status": "ok",
            }
        )
    return summary


def plot_pairwise_zonoid_3d(
    points: pd.DataFrame,
    output_prefix: str,
    title: str,
    x_label: str,
    y_label: str,
) -> None:
    coords = points[["population_share", "x_share", "y_share"]].to_numpy()
    fig = plt.figure(figsize=(10.5, 8.5))
    ax = fig.add_subplot(111, projection="3d")

    try:
        hull = ConvexHull(coords)
    except QhullError:
        hull = None
    if hull is not None:
        poly = Poly3DCollection(
            [coords[simplex] for simplex in hull.simplices],
            alpha=0.25,
            facecolor="#59A14F",
            edgecolor="#111827",
            linewidth=0.70,
        )
        ax.add_collection3d(poly)

    scatter = ax.scatter(
        points["population_share"],
        points["x_share"],
        points["y_share"],
        c=points["subset_size"],
        cmap="viridis",
        s=82,
        edgecolor="#111827",
        linewidth=0.35,
        alpha=0.92,
        depthshade=False,
    )

    set_tight_axis_limits_3d(ax, coords)
    ax.set_xlabel("Population Share", fontsize=13, fontweight="bold", labelpad=10)
    ax.set_ylabel(x_label, fontsize=13, fontweight="bold", labelpad=10)
    ax.set_zlabel(y_label, fontsize=13, fontweight="bold", labelpad=10)
    ax.set_title(title, fontsize=16, fontweight="bold", pad=18)
    ax.tick_params(axis="both", labelsize=10)
    ax.view_init(elev=24, azim=42)
    ax.grid(True)

    cbar = fig.colorbar(scatter, ax=ax, shrink=0.72, pad=0.10)
    cbar.set_label("Subset Size", fontsize=12, fontweight="bold")
    cbar.ax.tick_params(labelsize=10)

    fig.savefig(PLOTS_DIR / f"{output_prefix}.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / f"{output_prefix}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)



def plot_pairwise_zonoid_2d_panels(pairwise_points: pd.DataFrame) -> None:
    pairs = [("Direct", "Indirect"), ("Direct", "Inferred"), ("Indirect", "Inferred")]
    fig, axes = plt.subplots(3, 2, figsize=(13.5, 15.0))

    for row_idx, pair in enumerate(pairs):
        subset = pairwise_points[
            (pairwise_points["zonoid_label"] == "All harm categories")
            & (pairwise_points["pathway_x"] == pair[0])
            & (pairwise_points["pathway_y"] == pair[1])
        ].copy()
        panel_specs = [
            ("x_share", f"{pair[0]} Frequency Share"),
            ("y_share", f"{pair[1]} Frequency Share"),
        ]

        for col_idx, (share_col, y_label) in enumerate(panel_specs):
            ax = axes[row_idx, col_idx]
            coords = subset[["population_share", share_col]].to_numpy()
            try:
                hull = ConvexHull(coords)
            except QhullError:
                hull = None

            if hull is not None:
                hull_coords = coords[hull.vertices]
                hull_coords = np.vstack([hull_coords, hull_coords[0]])
                ax.fill(hull_coords[:, 0], hull_coords[:, 1], color="#59A14F", alpha=0.18)
                ax.plot(hull_coords[:, 0], hull_coords[:, 1], color="#111827", linewidth=2.0)

            scatter = ax.scatter(
                subset["population_share"],
                subset[share_col],
                c=subset["subset_size"],
                cmap="viridis",
                s=52,
                edgecolor="#111827",
                linewidth=0.35,
                alpha=0.92,
                zorder=3,
            )

            singletons = subset[subset["subset_size"] == 1]
            for _, singleton in singletons.iterrows():
                ax.annotate(
                    f"s{singleton['severity_levels']}",
                    (singleton["population_share"], singleton[share_col]),
                    xytext=(5, 5),
                    textcoords="offset points",
                    fontsize=10,
                    fontweight="bold",
                )

            set_tight_axis_limits_2d(ax, coords, pad_fraction=0.10)
            ax.set_xlabel("Population Share of Severity Levels", fontsize=12, fontweight="bold")
            ax.set_ylabel(y_label, fontsize=12, fontweight="bold")
            ax.set_title(f"{pair[0]} vs {pair[1]}: {y_label}", fontsize=13, fontweight="bold")
            ax.grid(True, color="#E5E7EB", linewidth=0.8)
            ax.tick_params(labelsize=10)

    cbar = fig.colorbar(scatter, ax=axes.ravel().tolist(), shrink=0.92, pad=0.015)
    cbar.set_label("Subset Size", fontsize=12, fontweight="bold")
    cbar.ax.tick_params(labelsize=10)
    fig.suptitle("MIT Pairwise Lorenz Zonoids: 2D Boundary Views", fontsize=18, fontweight="bold", y=0.995)
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_2d_boundary_panels.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_2d_boundary_panels.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_all_pairwise_zonoids(pairwise_points: pd.DataFrame) -> None:
    pairs = [("Direct", "Indirect"), ("Direct", "Inferred"), ("Indirect", "Inferred")]
    fig = plt.figure(figsize=(18, 6.8))

    for idx, pair in enumerate(pairs, start=1):
        ax = fig.add_subplot(1, 3, idx, projection="3d")
        subset = pairwise_points[
            (pairwise_points["zonoid_label"] == "All harm categories")
            & (pairwise_points["pathway_x"] == pair[0])
            & (pairwise_points["pathway_y"] == pair[1])
        ]
        coords = subset[["population_share", "x_share", "y_share"]].to_numpy()
        try:
            hull = ConvexHull(coords)
        except QhullError:
            hull = None
        if hull is not None:
            ax.add_collection3d(
                Poly3DCollection(
                    [coords[simplex] for simplex in hull.simplices],
                    alpha=0.24,
                    facecolor="#59A14F",
                    edgecolor="#111827",
                    linewidth=0.55,
                )
            )
        ax.scatter(
            subset["population_share"],
            subset["x_share"],
            subset["y_share"],
            c=subset["subset_size"],
            cmap="viridis",
            s=55,
            edgecolor="#111827",
            linewidth=0.25,
            alpha=0.92,
            depthshade=False,
        )
        set_tight_axis_limits_3d(ax, coords)
        ax.set_title(f"({chr(96 + idx)}) {pair[0]} vs {pair[1]}", fontsize=14, fontweight="bold")
        ax.set_xlabel("Population", fontsize=11, fontweight="bold", labelpad=8)
        ax.set_ylabel(f"{pair[0]} Share", fontsize=11, fontweight="bold", labelpad=8)
        ax.set_zlabel(f"{pair[1]} Share", fontsize=11, fontweight="bold", labelpad=8)
        ax.tick_params(axis="both", labelsize=8)
        ax.view_init(elev=24, azim=42)

    fig.suptitle("MIT Pairwise Severity-Level Lorenz Zonoids", fontsize=18, fontweight="bold", y=0.98)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_3d_panels.pdf", bbox_inches="tight")
    fig.savefig(PLOTS_DIR / "mit_zonoid_pairwise_3d_panels.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    freq = load_frequency_table()
    harm_categories = sorted(freq["harm_category"].unique())

    all_points = []
    summaries = []
    input_rows = []

    global_matrix = make_matrix(freq)
    global_points = compute_zonoid_points(global_matrix, "All harm categories")
    global_points.to_csv(PLOTS_DIR / "mit_zonoid_global_points_4d.csv", index=False)
    global_matrix.to_csv(PLOTS_DIR / "mit_zonoid_global_input_frequency_matrix.csv")
    global_summary = {"zonoid_label": "All harm categories", **convex_hull_summary(global_points)}
    pd.Series(global_summary).to_csv(PLOTS_DIR / "mit_zonoid_global_summary.csv", header=["value"])
    plot_3d_pathway_projection(
        global_points,
        "mit_zonoid_global",
        "MIT Severity-Level Lorenz Zonoid: All Harm Categories",
    )
    plot_pairwise_projections(
        global_points,
        "mit_zonoid_global",
        "MIT Severity-Level Lorenz Zonoid Pairwise Projections: All Harm Categories",
    )
    plot_simplex_projection(
        global_points,
        "mit_zonoid_global",
        "MIT Severity-Level Lorenz Zonoid Simplex Projection: All Harm Categories",
    )

    for harm_category in harm_categories:
        matrix = make_matrix(freq, harm_category)
        points = compute_zonoid_points(matrix, harm_category)
        all_points.append(points)
        summaries.append({"zonoid_label": harm_category, **convex_hull_summary(points)})

        matrix_long = matrix.reset_index().melt(id_vars="rating", var_name="pathway", value_name="freq")
        matrix_long.insert(0, "harm_category", harm_category)
        input_rows.append(matrix_long)

    per_category_points = pd.concat(all_points, ignore_index=True)
    per_category_points.to_csv(PLOTS_DIR / "mit_zonoid_points_4d_by_harm_category.csv", index=False)
    pd.DataFrame(summaries).to_csv(PLOTS_DIR / "mit_zonoid_summary_by_harm_category.csv", index=False)
    pd.concat(input_rows, ignore_index=True).to_csv(
        PLOTS_DIR / "mit_zonoid_input_frequency_matrix_by_harm_category.csv",
        index=False,
    )

    pairwise_pairs = [("Direct", "Indirect"), ("Direct", "Inferred"), ("Indirect", "Inferred")]
    pairwise_points = []
    pairwise_summaries = []
    for pair in pairwise_pairs:
        points = compute_pairwise_zonoid_points(global_matrix, pair, "All harm categories")
        pairwise_points.append(points)
        pairwise_summaries.append(
            {
                "zonoid_label": "All harm categories",
                "pathway_x": pair[0],
                "pathway_y": pair[1],
                **pairwise_hull_summary(points),
            }
        )
        safe_pair = f"{pair[0].lower()}_{pair[1].lower()}"
        plot_pairwise_zonoid_3d(
            points,
            f"mit_zonoid_pairwise_{safe_pair}_3d",
            f"MIT Pairwise Lorenz Zonoid: {pair[0]} vs {pair[1]}",
            f"{pair[0]} Frequency Share",
            f"{pair[1]} Frequency Share",
        )

    pairwise_points_df = pd.concat(pairwise_points, ignore_index=True)
    pairwise_points_df.to_csv(PLOTS_DIR / "mit_zonoid_pairwise_points_3d.csv", index=False)
    pd.DataFrame(pairwise_summaries).to_csv(PLOTS_DIR / "mit_zonoid_pairwise_summary.csv", index=False)
    plot_all_pairwise_zonoids(pairwise_points_df)
    plot_pairwise_zonoid_2d_panels(pairwise_points_df)

    print(f"Wrote corrected zonoid outputs to {PLOTS_DIR}")
    print("Computed 32 subset points for the aggregate zonoid and 32 points for each pairwise zonoid.")


if __name__ == "__main__":
    main()