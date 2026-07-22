from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_INPUT = Path(__file__).resolve().parents[1] / "input.csv"
FALLBACK_INPUT = Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv")
BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE_DIR / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
WORKBOOK = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_tables.xlsx"
POINTS_CSV = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_points.csv"
SUMMARY_CSV = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_summary.csv"
PLOT_PDF = PLOTS_DIR / "mit_pairwise_zonoid_2pow5_boundary_panels.pdf"
PLOT_PNG = PLOTS_DIR / "mit_pairwise_zonoid_2pow5_boundary_panels.png"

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
SEVERITY_LEVELS = [1, 2, 3, 4, 5]
COLORS = {
    ("Direct", "Indirect"): "#1f77b4",
    ("Direct", "Inferred"): "#2ca02c",
    ("Indirect", "Inferred"): "#d62728",
}


def load_raw(input_csv: Path) -> pd.DataFrame:
    usecols = [
        f"{harm}_Severity_{pathway}"
        for harm in HARM_DIMENSIONS
        for pathway in ["Direct", "Indirect", "Inferred"]
    ]
    return pd.read_csv(input_csv, usecols=usecols)


def severity_level_frequency_pairs(raw: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    rows = []
    for severity in SEVERITY_LEVELS:
        row = {"severity_level": severity}
        for pathway in pair:
            cols = [f"{harm}_Severity_{pathway}" for harm in HARM_DIMENSIONS]
            values = raw[cols].apply(pd.to_numeric, errors="coerce")
            row[pathway] = int((values == severity).sum().sum())
        rows.append(row)
    return pd.DataFrame(rows)


def frac(num: int, den: int) -> str:
    if den == 0:
        return "0/0"
    if num == 0:
        return "0"
    if num == den:
        return "1"
    return f"{num}/{den}"


def enumerate_2pow5_points(freq: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    first, second = pair
    n = len(freq)
    first_total = int(freq[first].sum())
    second_total = int(freq[second].sum())
    rows = []
    for size in range(1, n + 1):
        for subset in combinations(SEVERITY_LEVELS, size):
            selected = freq[freq["severity_level"].isin(subset)]
            first_sum = int(selected[first].sum())
            second_sum = int(selected[second].sum())
            groups = "{" + ",".join(
                f"({int(r['severity_level'])},{int(r[first])},{int(r[second])})"
                for _, r in selected.iterrows()
            ) + "}"
            rows.append(
                {
                    "Size": size,
                    "Severity levels": "{" + ",".join(str(s) for s in subset) + "}",
                    "Groups": groups,
                    "Point of the Lorenz zonoid": f"({frac(size, n)}, {frac(first_sum, first_total)}, {frac(second_sum, second_total)})",
                    "population_share": size / n,
                    f"{first}_share": first_sum / first_total if first_total else 0,
                    f"{second}_share": second_sum / second_total if second_total else 0,
                    f"{first}_sum": first_sum,
                    f"{first}_total": first_total,
                    f"{second}_sum": second_sum,
                    f"{second}_total": second_total,
                }
            )
    rows.append(
        {
            "Size": 0,
            "Severity levels": "{}",
            "Groups": "{}",
            "Point of the Lorenz zonoid": "(0, 0, 0)",
            "population_share": 0.0,
            f"{first}_share": 0.0,
            f"{second}_share": 0.0,
            f"{first}_sum": 0,
            f"{first}_total": first_total,
            f"{second}_sum": 0,
            f"{second}_total": second_total,
        }
    )
    points = pd.DataFrame(rows)
    order_cols = ["Size", f"{first}_share", f"{second}_share"]
    return points.sort_values(order_cols).reset_index(drop=True)


def convex_hull_2d(coords: np.ndarray) -> np.ndarray:
    pts = sorted(set(map(tuple, np.round(coords, 12))))
    if len(pts) <= 1:
        return np.array(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def plot(points: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.1), constrained_layout=True)
    for ax, pair in zip(axes, PATHWAY_PAIRS):
        first, second = pair
        subset = points[points["pathway_pair"] == f"{first} vs {second}"]
        x_col = f"{first}_share"
        y_col = f"{second}_share"
        coords = subset[[x_col, y_col]].to_numpy(float)
        hull = convex_hull_2d(coords)
        color = COLORS[pair]
        if len(hull):
            closed = np.vstack([hull, hull[0]])
            ax.fill(closed[:, 0], closed[:, 1], color=color, alpha=0.18, label="2^5 zonoid boundary")
            ax.plot(closed[:, 0], closed[:, 1], color=color, linewidth=2.5)
        ax.scatter(subset[x_col], subset[y_col], s=42, color="#111827", alpha=0.8, edgecolor="white", linewidth=0.5, label="subset point")
        for _, row in subset[subset["Size"].isin([1, 4])].iterrows():
            ax.annotate(row["Severity levels"], (row[x_col], row[y_col]), xytext=(4, 3), textcoords="offset points", fontsize=8)
        ax.plot([0, 1], [0, 1], linestyle="--", color="#6b7280", linewidth=1.1, label="Equality line")
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.03, 1.03)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, color="#e5e7eb", linewidth=0.8)
        ax.set_title(f"{first} vs {second}", fontsize=15, fontweight="bold")
        ax.set_xlabel(f"{first} frequency share", fontsize=13, fontweight="bold")
        ax.set_ylabel(f"{second} frequency share", fontsize=13, fontweight="bold")
        ax.tick_params(labelsize=11)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=12, bbox_to_anchor=(0.5, -0.07))
    fig.suptitle("MIT severity-level pairwise Lorenz zonoid projections (2^5)", fontsize=18, fontweight="bold")
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PDF, bbox_inches="tight")
    fig.savefig(PLOT_PNG, dpi=300, bbox_inches="tight")
    plt.close(fig)


def write_outputs(raw: pd.DataFrame) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    all_points = []
    summary_rows = []
    with pd.ExcelWriter(WORKBOOK, engine="openpyxl") as writer:
        for pair in PATHWAY_PAIRS:
            first, second = pair
            freq = severity_level_frequency_pairs(raw, pair)
            points = enumerate_2pow5_points(freq, pair)
            points.insert(0, "pathway_pair", f"{first} vs {second}")
            freq.to_excel(writer, sheet_name=f"freq_{first}_{second}"[:31], index=False)
            points.to_excel(writer, sheet_name=f"table_{first}_{second}"[:31], index=False)
            all_points.append(points)
            summary_rows.append(
                {
                    "Pathway pair": f"{first} vs {second}",
                    "n used in zonoid formula": 5,
                    "Reason n equals 5": "The five severity levels are treated as the five grouped observations.",
                    "Number of non-empty subsets": 31,
                    "Number of subsets including empty set": 32,
                    "Pathway 1 total frequency": int(freq[first].sum()),
                    "Pathway 2 total frequency": int(freq[second].sum()),
                }
            )
        summary = pd.DataFrame(summary_rows)
        summary.to_excel(writer, sheet_name="summary", index=False)
    points_df = pd.concat(all_points, ignore_index=True)
    points_df.to_csv(POINTS_CSV, index=False)
    summary.to_csv(SUMMARY_CSV, index=False)
    plot(points_df)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute MIT pairwise severity-level Lorenz zonoids with n=5 and 2^5 subsets.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Path to raw MIT CSV. Defaults to MIT/input.csv; falls back to the original local export if available.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_csv = args.input
    if not input_csv.exists() and FALLBACK_INPUT.exists():
        input_csv = FALLBACK_INPUT
    if not input_csv.exists():
        raise FileNotFoundError(f"Raw MIT CSV not found: {args.input}")
    raw = load_raw(input_csv)
    write_outputs(raw)
    print(WORKBOOK)
    print(PLOT_PDF)


if __name__ == "__main__":
    main()
