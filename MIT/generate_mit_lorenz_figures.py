#!/usr/bin/env python3

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RESULTS_DIR = Path("MIT/results")
OUT_DIR = Path("MIT")
PATHWAYS = ["Direct", "Indirect", "Inferred"]
PANEL_LABELS = {"Direct": "(a) Direct", "Indirect": "(b) Indirect", "Inferred": "(c) Inferred"}
COLORS = [
    "#0066CC", "#7EC8FF", "#FF2D2D", "#FFB3B3", "#2CB1A1",
    "#77E89A", "#FF8700", "#FFD166", "#6F42C1", "#D6DCE8",
]


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, list[str], dict[str, str]]:
    curves = pd.read_csv(RESULTS_DIR / "mit_aih_curve_points.csv")
    metrics = pd.read_csv(RESULTS_DIR / "mit_aih_by_harm_category.csv")
    direct_metrics = metrics[metrics["pathway"] == "Direct"].set_index("harm_category")["AIH"]
    categories = direct_metrics.sort_values(ascending=False).index.tolist()
    color_map = {category: COLORS[idx % len(COLORS)] for idx, category in enumerate(categories)}
    return curves, metrics, categories, color_map


def style_axis(ax: plt.Axes, pathway: str, show_xlabel: bool) -> None:
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_title(PANEL_LABELS[pathway], loc="left", fontsize=20, fontweight="bold", pad=10)
    ax.set_ylabel("Normalized Severity Rating Rank", fontsize=17, fontweight="bold", labelpad=10)
    if show_xlabel:
        ax.set_xlabel("Cumulative Share of MIT Incident Ratings", fontsize=18, fontweight="bold", labelpad=10)
    else:
        ax.set_xlabel("")
    ax.tick_params(axis="both", labelsize=14)
    ax.grid(True, color="#DDDDDD", linewidth=0.9)
    ax.set_axisbelow(True)


def plot_single_pathway(pathway: str) -> None:
    curves, metrics, categories, color_map = load_data()
    pathway_curves = curves[curves["pathway"] == pathway]
    pathway_metrics = metrics[metrics["pathway"] == pathway].set_index("harm_category")["AIH"]

    fig, ax = plt.subplots(figsize=(13.5, 8.0))
    for category in categories:
        group = pathway_curves[pathway_curves["harm_category"] == category].sort_values("rating")
        x_vals = [0.0] + group["F_k"].tolist()
        y_vals = [0.0] + group["normalized_rank"].tolist()
        ax.plot(
            x_vals,
            y_vals,
            marker="o",
            markersize=5.5,
            linewidth=2.8,
            color=color_map[category],
            label=f"{category} ({pathway_metrics[category]:.3f})",
        )

    ax.plot([0, 1], [0, 1], linestyle=(0, (5, 5)), color="black", linewidth=2.2, label="Equality Line")
    style_axis(ax, pathway, show_xlabel=True)
    ax.legend(
        title="MIT Harm Categories",
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=False,
        fontsize=19,
        title_fontsize=21,
        labelspacing=0.55,
        handlelength=2.2,
        handletextpad=0.55,
    )
    fig.savefig(OUT_DIR / f"mit_lorenz_{pathway.lower()}.pdf", format="pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / f"mit_lorenz_{pathway.lower()}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_combined_pathways() -> None:
    curves, _metrics, categories, color_map = load_data()
    fig, axes = plt.subplots(nrows=3, ncols=1, figsize=(13.5, 21.0), sharex=True, sharey=True)

    handles = []
    labels = []
    for ax, pathway in zip(axes, PATHWAYS):
        pathway_curves = curves[curves["pathway"] == pathway]
        for category in categories:
            group = pathway_curves[pathway_curves["harm_category"] == category].sort_values("rating")
            x_vals = [0.0] + group["F_k"].tolist()
            y_vals = [0.0] + group["normalized_rank"].tolist()
            line, = ax.plot(
                x_vals,
                y_vals,
                marker="o",
                markersize=4.6,
                linewidth=2.4,
                color=color_map[category],
                label=category,
            )
            if pathway == "Direct":
                handles.append(line)
                labels.append(category)

        equality_line, = ax.plot(
            [0, 1],
            [0, 1],
            linestyle=(0, (5, 5)),
            color="black",
            linewidth=2.0,
            label="Equality Line",
        )
        style_axis(ax, pathway, show_xlabel=(pathway == "Inferred"))

    handles.append(equality_line)
    labels.append("Equality Line")

    fig.legend(
        handles,
        labels,
        title="MIT Harm Categories",
        loc="center left",
        bbox_to_anchor=(0.79, 0.5),
        frameon=False,
        fontsize=19,
        title_fontsize=21,
        labelspacing=0.82,
        handlelength=2.2,
        handletextpad=0.55,
    )
    fig.subplots_adjust(left=0.08, right=0.76, top=0.985, bottom=0.055, hspace=0.22)
    fig.savefig(OUT_DIR / "mit_lorenz_pathways_combined.pdf", format="pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "mit_lorenz_pathways_combined.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    for pathway in PATHWAYS:
        plot_single_pathway(pathway)
    plot_combined_pathways()


if __name__ == "__main__":
    main()