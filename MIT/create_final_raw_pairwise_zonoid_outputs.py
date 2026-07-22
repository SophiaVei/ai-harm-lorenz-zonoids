from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_INPUT = Path(__file__).resolve().parent / "input.csv"
FALLBACK_INPUT = Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv")
RESULTS_DIR = Path(__file__).resolve().parent / "results"
PLOTS_DIR = RESULTS_DIR / "plots" / "raw_pairwise"
WORKBOOK = RESULTS_DIR / "mit_raw_pairwise_zonoid_final_tables.xlsx"
VERTICES_CSV = PLOTS_DIR / "mit_raw_pairwise_zonoid_final_boundary_vertices.csv"
SUMMARY_CSV = PLOTS_DIR / "mit_raw_pairwise_zonoid_final_summary.csv"
PLOT_PDF = PLOTS_DIR / "mit_raw_pairwise_zonoid_final_boundary_panels.pdf"
PLOT_PNG = PLOTS_DIR / "mit_raw_pairwise_zonoid_final_boundary_panels.png"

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


def raw_pair_observations(raw: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    first, second = pair
    frames = []
    for harm in HARM_DIMENSIONS:
        frame = pd.DataFrame(
            {
                "harm_category": harm.replace("_", " "),
                first: pd.to_numeric(raw[f"{harm}_Severity_{first}"], errors="coerce").fillna(0).astype(int),
                second: pd.to_numeric(raw[f"{harm}_Severity_{second}"], errors="coerce").fillna(0).astype(int),
            }
        )
        frames.append(frame)
    observations = pd.concat(frames, ignore_index=True)
    return observations[(observations[first] > 0) | (observations[second] > 0)].reset_index(drop=True)


def pair_frequency_table(observations: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    first, second = pair
    return (
        observations.groupby([first, second], dropna=False)
        .size()
        .reset_index(name="Raw frequency")
        .sort_values([first, second])
        .reset_index(drop=True)
    )


def frac(num: int, den: int) -> str:
    if den == 0:
        return "0/0"
    if num == 0:
        return "0"
    if num == den:
        return "1"
    return f"{num}/{den}"


def table1_compact(freq: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    first, second = pair
    n = int(freq["Raw frequency"].sum())
    first_total = int((freq[first] * freq["Raw frequency"]).sum())
    second_total = int((freq[second] * freq["Raw frequency"]).sum())
    rows = []
    for _, row in freq.iterrows():
        x = int(row[first])
        y = int(row[second])
        f = int(row["Raw frequency"])
        x_sum = f * x
        y_sum = f * y
        rows.append(
            {
                "Size": f,
                "Groups": f"{{({x},{y})}}",
                "Point of the Lorenz zonoid": f"({frac(f, n)}, {frac(x_sum, first_total)}, {frac(y_sum, second_total)})",
                "Point decimal": f"({f / n:.6f}, {x_sum / first_total:.6f}, {y_sum / second_total:.6f})",
                "Raw frequency": f,
                f"{first} severity sum": x_sum,
                f"Total {first} severity": first_total,
                f"{second} severity sum": y_sum,
                f"Total {second} severity": second_total,
            }
        )
    rows.append(
        {
            "Size": n,
            "Groups": "All observed raw pairs",
            "Point of the Lorenz zonoid": "(1, 1, 1)",
            "Point decimal": "(1.000000, 1.000000, 1.000000)",
            "Raw frequency": n,
            f"{first} severity sum": first_total,
            f"Total {first} severity": first_total,
            f"{second} severity sum": second_total,
            f"Total {second} severity": second_total,
        }
    )
    return pd.DataFrame(rows)


def support_vertices(generators: np.ndarray) -> np.ndarray:
    """Exact 2D projected zonotope vertices from positive generator vectors."""
    angles = []
    for gx, gy in generators:
        if gx == 0 and gy == 0:
            continue
        a = np.arctan2(gy, gx)
        angles.extend([(a + np.pi / 2) % (2 * np.pi), (a + 3 * np.pi / 2) % (2 * np.pi)])
    if not angles:
        return np.array([[0.0, 0.0]])
    breaks = np.array(sorted(set(round(float(a), 14) for a in angles)))
    mids = []
    for i, a in enumerate(breaks):
        b = breaks[(i + 1) % len(breaks)]
        if i == len(breaks) - 1:
            b += 2 * np.pi
        mids.append((a + b) / 2)
    points = []
    for theta in mids:
        u = np.array([np.cos(theta), np.sin(theta)])
        dots = generators @ u
        points.append(generators[dots > 1e-14].sum(axis=0))
    points.append(np.array([0.0, 0.0]))
    points.append(generators.sum(axis=0))
    unique = np.unique(np.round(np.vstack(points), 12), axis=0)
    center = unique.mean(axis=0)
    order = np.argsort(np.arctan2(unique[:, 1] - center[1], unique[:, 0] - center[0]))
    return unique[order]


def final_pair_outputs(raw: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    workbook_sheets = {}
    all_vertices = []
    summary_rows = []
    for pair in PATHWAY_PAIRS:
        first, second = pair
        obs = raw_pair_observations(raw, pair)
        freq = pair_frequency_table(obs, pair)
        table = table1_compact(freq, pair)
        n = int(freq["Raw frequency"].sum())
        first_total = int((freq[first] * freq["Raw frequency"]).sum())
        second_total = int((freq[second] * freq["Raw frequency"]).sum())
        generators = np.column_stack(
            [
                freq[first].to_numpy(float) * freq["Raw frequency"].to_numpy(float) / first_total,
                freq[second].to_numpy(float) * freq["Raw frequency"].to_numpy(float) / second_total,
            ]
        )
        vertices = support_vertices(generators)
        pair_vertices = []
        for idx, (vx, vy) in enumerate(vertices, start=1):
            pair_vertices.append(
                {
                    "pathway_pair": f"{first} vs {second}",
                    "vertex_order": idx,
                    f"{first}_severity_share": vx,
                    f"{second}_severity_share": vy,
                }
            )
        all_vertices.extend(pair_vertices)
        workbook_sheets[f"{first}_{second}"] = table
        workbook_sheets[f"freq_{first}_{second}"] = freq
        workbook_sheets[f"vertices_{first}_{second}"] = pd.DataFrame(pair_vertices)
        summary_rows.append(
            {
                "Pathway pair": f"{first} vs {second}",
                "Pathway 1": first,
                "Pathway 2": second,
                "Raw bivariate observations after excluding (0,0)": n,
                "Distinct observed raw pairs": len(freq),
                "Total pathway 1 severity": first_total,
                "Total pathway 2 severity": second_total,
                "Exact full subset count for raw observations": f"2^{n} - 1",
                "Exact full subset count for distinct pair groups": f"2^{len(freq)} - 1",
                "Figure basis": "Exact 2D projection boundary from frequency-weighted raw pair generators",
            }
        )
    summary = pd.DataFrame(summary_rows)
    workbook_sheets["summary"] = summary
    return workbook_sheets, pd.DataFrame(all_vertices), summary


def write_workbook(sheets: dict[str, pd.DataFrame]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(WORKBOOK, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)


def plot(vertices: pd.DataFrame, sheets: dict[str, pd.DataFrame]) -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2), constrained_layout=True)
    for ax, pair in zip(axes, PATHWAY_PAIRS):
        first, second = pair
        pair_name = f"{first} vs {second}"
        vx = f"{first}_severity_share"
        vy = f"{second}_severity_share"
        v = vertices[vertices["pathway_pair"] == pair_name][[vx, vy]].to_numpy(float)
        color = COLORS[pair]
        if len(v):
            closed = np.vstack([v, v[0]])
            ax.fill(closed[:, 0], closed[:, 1], color=color, alpha=0.18, label="Projected zonoid")
            ax.plot(closed[:, 0], closed[:, 1], color=color, linewidth=2.4)
        freq = sheets[f"freq_{first}_{second}"]
        total_x = float((freq[first] * freq["Raw frequency"]).sum())
        total_y = float((freq[second] * freq["Raw frequency"]).sum())
        gx = freq[first] * freq["Raw frequency"] / total_x
        gy = freq[second] * freq["Raw frequency"] / total_y
        sizes = 25 + 220 * (freq["Raw frequency"] / freq["Raw frequency"].max())
        ax.scatter(gx, gy, s=sizes, color="#111827", alpha=0.72, edgecolor="white", linewidth=0.45, label="Observed pair contribution")
        largest = freq.sort_values("Raw frequency", ascending=False).head(3)
        for _, row in largest.iterrows():
            x = row[first] * row["Raw frequency"] / total_x
            y = row[second] * row["Raw frequency"] / total_y
            ax.annotate(f"({int(row[first])},{int(row[second])})", (x, y), xytext=(5, 4), textcoords="offset points", fontsize=10, fontweight="bold")
        ax.plot([0, 1], [0, 1], linestyle="--", color="#6b7280", linewidth=1.2, label="Equality line")
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, color="#e5e7eb", linewidth=0.8)
        ax.set_title(pair_name, fontsize=15, fontweight="bold")
        ax.set_xlabel(f"{first} severity share", fontsize=13, fontweight="bold")
        ax.set_ylabel(f"{second} severity share", fontsize=13, fontweight="bold")
        ax.tick_params(labelsize=11)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=12, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle("MIT raw pairwise Lorenz zonoid projections", fontsize=18, fontweight="bold")
    fig.savefig(PLOT_PDF, bbox_inches="tight")
    fig.savefig(PLOT_PNG, dpi=300, bbox_inches="tight")
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create final raw-data MIT pairwise Lorenz zonoid tables and plots.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Path to the raw MIT CSV export. Defaults to MIT/input.csv.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_csv = args.input
    if not input_csv.exists() and FALLBACK_INPUT.exists():
        input_csv = FALLBACK_INPUT
    if not input_csv.exists():
        raise FileNotFoundError(f"Raw MIT CSV not found: {args.input}")
    raw = load_raw(input_csv)
    sheets, vertices, summary = final_pair_outputs(raw)
    write_workbook(sheets)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    vertices.to_csv(VERTICES_CSV, index=False)
    summary.to_csv(SUMMARY_CSV, index=False)
    plot(vertices, sheets)
    print(WORKBOOK)
    print(PLOT_PDF)


if __name__ == "__main__":
    main()

