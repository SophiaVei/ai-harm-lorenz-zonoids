from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_INPUT = Path(__file__).resolve().parents[2] / "input.csv"
FALLBACK_INPUT = Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv")
BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE_DIR / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
BY_CATEGORY_DIR = RESULTS_DIR / "by_harm_category"
BY_CATEGORY_PLOTS_DIR = BY_CATEGORY_DIR / "plots"
WORKBOOK = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_tables.xlsx"
POINTS_CSV = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_points.csv"
SUMMARY_CSV = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_summary.csv"
PLOT_PDF = PLOTS_DIR / "mit_pairwise_zonoid_2pow5_univariate_boundary_panels.pdf"
PLOT_PNG = PLOTS_DIR / "mit_pairwise_zonoid_2pow5_univariate_boundary_panels.png"
FREQUENCY_TABLES_XLSX = RESULTS_DIR / "mit_severity_level_frequency_by_harm_category.xlsx"
FREQUENCY_TABLES_CSV = RESULTS_DIR / "mit_severity_level_frequency_by_harm_category.csv"
UNIVARIATE_POINTS_CSV = RESULTS_DIR / "mit_pairwise_zonoid_2pow5_univariate_points.csv"
BY_CATEGORY_WORKBOOK = BY_CATEGORY_DIR / "mit_pairwise_zonoid_2pow5_by_harm_category_tables.xlsx"
BY_CATEGORY_POINTS_CSV = BY_CATEGORY_DIR / "mit_pairwise_zonoid_2pow5_by_harm_category_points.csv"
BY_CATEGORY_SUMMARY_CSV = BY_CATEGORY_DIR / "mit_pairwise_zonoid_2pow5_by_harm_category_summary.csv"
BY_CATEGORY_UNIVARIATE_POINTS_CSV = BY_CATEGORY_DIR / "mit_pairwise_zonoid_2pow5_by_harm_category_univariate_points.csv"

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
PAIR_CODES = {("Direct", "Indirect"): "DI", ("Direct", "Inferred"): "DF", ("Indirect", "Inferred"): "IF"}
CATEGORY_CODES = {
    "Physical": "phys",
    "Infrastructure": "infra",
    "Property": "prop",
    "Financial": "fin",
    "Environmental": "env",
    "Malicious Content": "mal",
    "Differential Treatment": "diff",
    "Civil Rights": "civil",
    "Democracy": "demo",
    "Privacy": "priv",
}


def label_harm(harm: str) -> str:
    return harm.replace("_", " ")


def safe_name(label: str) -> str:
    return label.lower().replace(" ", "_").replace("&", "and")


def load_raw(input_csv: Path) -> pd.DataFrame:
    usecols = [
        f"{harm}_Severity_{pathway}"
        for harm in HARM_DIMENSIONS
        for pathway in ["Direct", "Indirect", "Inferred"]
    ]
    return pd.read_csv(input_csv, usecols=usecols)


def severity_level_frequency_pairs(
    raw: pd.DataFrame,
    pair: tuple[str, str],
    harm_dimension: str | None = None,
) -> pd.DataFrame:
    rows = []
    harms = [harm_dimension] if harm_dimension else HARM_DIMENSIONS
    for severity in SEVERITY_LEVELS:
        row = {"severity_level": severity}
        for pathway in pair:
            cols = [f"{harm}_Severity_{pathway}" for harm in harms]
            values = raw[cols].apply(pd.to_numeric, errors="coerce")
            row[pathway] = int((values == severity).sum().sum())
        rows.append(row)
    return pd.DataFrame(rows)


def severity_level_frequency_table(
    raw: pd.DataFrame,
    harm_dimension: str | None = None,
) -> pd.DataFrame:
    rows = []
    harms = [harm_dimension] if harm_dimension else HARM_DIMENSIONS
    for severity in SEVERITY_LEVELS:
        row = {"severity_level": severity}
        for pathway in ["Direct", "Indirect", "Inferred"]:
            cols = [f"{harm}_Severity_{pathway}" for harm in harms]
            values = raw[cols].apply(pd.to_numeric, errors="coerce")
            row[pathway.lower()] = int((values == severity).sum().sum())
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
    for size in range(0, n + 1):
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


def univariate_points(points: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for pair in PATHWAY_PAIRS:
        first, second = pair
        pair_name = f"{first} vs {second}"
        group = points[points["pathway_pair"] == pair_name]
        for pathway in pair:
            share_col = f"{pathway}_share"
            sum_col = f"{pathway}_sum"
            total_col = f"{pathway}_total"
            for _, row in group.iterrows():
                rows.append(
                    {
                        "analysis_scope": row["analysis_scope"],
                        "pathway_pair": pair_name,
                        "view_pathway": pathway,
                        "Size": int(row["Size"]),
                        "Severity levels": row["Severity levels"],
                        "Groups": row["Groups"],
                        "population_share": float(row["population_share"]),
                        "frequency_share": float(row[share_col]),
                        "frequency_sum": int(row[sum_col]),
                        "total_frequency": int(row[total_col]),
                    }
                )
    return pd.DataFrame(rows)


def plot(points: pd.DataFrame, output_pdf: Path, output_png: Path, title: str) -> None:
    uni = univariate_points(points)
    panels = [
        ("Direct vs Indirect", "Direct"),
        ("Direct vs Indirect", "Indirect"),
        ("Direct vs Inferred", "Direct"),
        ("Direct vs Inferred", "Inferred"),
        ("Indirect vs Inferred", "Indirect"),
        ("Indirect vs Inferred", "Inferred"),
    ]
    fig, axes = plt.subplots(3, 2, figsize=(13.5, 16), constrained_layout=True)
    axes = axes.ravel()
    for ax, (pair_name, pathway) in zip(axes, panels):
        subset = uni[(uni["pathway_pair"] == pair_name) & (uni["view_pathway"] == pathway)].copy()
        coords = subset[["population_share", "frequency_share"]].to_numpy(float)
        hull = convex_hull_2d(coords)
        pair = tuple(pair_name.split(" vs "))
        color = COLORS[pair]
        if len(hull):
            closed = np.vstack([hull, hull[0]])
            ax.fill(closed[:, 0], closed[:, 1], color=color, alpha=0.16, label="2^5 boundary")
            ax.plot(closed[:, 0], closed[:, 1], color="#172033", linewidth=2.2)
        scatter = ax.scatter(
            subset["population_share"],
            subset["frequency_share"],
            c=subset["Size"],
            cmap="viridis",
            s=44,
            alpha=0.86,
            edgecolor="#172033",
            linewidth=0.35,
            vmin=0,
            vmax=5,
        )
        singletons = subset[subset["Size"] == 1]
        for _, row in singletons.iterrows():
            label = "s" + str(row["Severity levels"]).strip("{}").replace(",", "")
            ax.annotate(label, (row["population_share"], row["frequency_share"]), xytext=(5, 3), textcoords="offset points", fontsize=9, fontweight="bold")
        ax.set_title(f"{pair_name}: {pathway} frequency share", fontsize=13, fontweight="bold")
        ax.set_xlabel("Population share of severity levels", fontsize=11, fontweight="bold")
        ax.set_ylabel(f"{pathway} frequency share", fontsize=11, fontweight="bold")
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.10, 1.10)
        ax.grid(True, color="#e5e7eb", linewidth=0.8)
        ax.tick_params(labelsize=10)
    cbar = fig.colorbar(scatter, ax=axes, shrink=0.72, pad=0.02)
    cbar.set_label("Subset size", fontsize=12, fontweight="bold")
    fig.suptitle(title, fontsize=20, fontweight="bold")
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_pdf, bbox_inches="tight")
    fig.savefig(output_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def compute_case(raw: pd.DataFrame, label: str, harm_dimension: str | None = None) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    sheets = {}
    all_points = []
    summary_rows = []
    for pair in PATHWAY_PAIRS:
        first, second = pair
        freq = severity_level_frequency_pairs(raw, pair, harm_dimension)
        points = enumerate_2pow5_points(freq, pair)
        points.insert(0, "analysis_scope", label)
        points.insert(1, "pathway_pair", f"{first} vs {second}")
        all_points.append(points)
        pair_code = PAIR_CODES[pair]
        sheets[f"freq_{pair_code}"] = freq
        sheets[f"table_{pair_code}"] = points
        summary_rows.append(
            {
                "Analysis scope": label,
                "Pathway pair": f"{first} vs {second}",
                "n used in zonoid formula": 5,
                "Reason n equals 5": "The five severity levels are treated as the five grouped observations.",
                "Number of non-empty subsets": 31,
                "Number of subsets including empty set": 32,
                "Pathway 1 total frequency": int(freq[first].sum()),
                "Pathway 2 total frequency": int(freq[second].sum()),
            }
        )
    points_df = pd.concat(all_points, ignore_index=True)
    summary = pd.DataFrame(summary_rows)
    sheets["summary"] = summary
    return sheets, points_df, summary


def write_pooled_outputs(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    sheets, points, summary = compute_case(raw, "All harm categories")
    with pd.ExcelWriter(WORKBOOK, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    points.to_csv(POINTS_CSV, index=False)
    univariate_points(points).to_csv(UNIVARIATE_POINTS_CSV, index=False)
    summary.to_csv(SUMMARY_CSV, index=False)
    plot(points, PLOT_PDF, PLOT_PNG, "MIT Pairwise Lorenz Zonoids: univariate 2^5 boundary views")
    return points, summary


def write_by_category_outputs(raw: pd.DataFrame) -> None:
    BY_CATEGORY_DIR.mkdir(parents=True, exist_ok=True)
    all_points = []
    all_univariate = []
    all_summary = []
    frequency_rows = []
    with pd.ExcelWriter(BY_CATEGORY_WORKBOOK, engine="openpyxl") as writer, pd.ExcelWriter(FREQUENCY_TABLES_XLSX, engine="openpyxl") as freq_writer:
        for harm in HARM_DIMENSIONS:
            label = label_harm(harm)
            code = CATEGORY_CODES[label]
            freq_table = severity_level_frequency_table(raw, harm)
            freq_table.insert(0, "harm_category", label)
            frequency_rows.append(freq_table)
            freq_table.to_excel(freq_writer, sheet_name=code[:31], index=False)
            sheets, points, summary = compute_case(raw, label, harm)
            all_points.append(points)
            all_univariate.append(univariate_points(points))
            all_summary.append(summary)
            for name, frame in sheets.items():
                frame.to_excel(writer, sheet_name=f"{code}_{name}"[:31], index=False)
            plot(
                points,
                BY_CATEGORY_PLOTS_DIR / f"mit_pairwise_zonoid_2pow5_{safe_name(label)}.pdf",
                BY_CATEGORY_PLOTS_DIR / f"mit_pairwise_zonoid_2pow5_{safe_name(label)}.png",
                f"MIT severity-level pairwise zonoid (2^5): {label}",
            )
    pd.concat(all_points, ignore_index=True).to_csv(BY_CATEGORY_POINTS_CSV, index=False)
    pd.concat(all_univariate, ignore_index=True).to_csv(BY_CATEGORY_UNIVARIATE_POINTS_CSV, index=False)
    pd.concat(all_summary, ignore_index=True).to_csv(BY_CATEGORY_SUMMARY_CSV, index=False)
    pd.concat(frequency_rows, ignore_index=True).to_csv(FREQUENCY_TABLES_CSV, index=False)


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
    write_pooled_outputs(raw)
    write_by_category_outputs(raw)
    print(WORKBOOK)
    print(BY_CATEGORY_WORKBOOK)
    print(PLOT_PDF)
    print(BY_CATEGORY_PLOTS_DIR)


if __name__ == "__main__":
    main()
