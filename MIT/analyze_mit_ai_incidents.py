"""Compute ordinal AIH for the MIT AI Incident Tracker export.

The input CSV is expected locally and is not committed to this repository. The
script reads only the severity columns needed for the AIH pre-analysis and writes
aggregate outputs used by the Streamlit app.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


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

PATHWAYS = ["Direct", "Indirect", "Inferred"]


def display_label(value: str) -> str:
    return value.replace("_", " ")


def build_long_severity_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for pathway in PATHWAYS:
        for dimension in HARM_DIMENSIONS:
            col = f"{dimension}_Severity_{pathway}"
            if col not in df.columns:
                continue
            tmp = df[[col]].copy().rename(columns={col: "rating"})
            tmp["pathway"] = pathway
            tmp["harm_category"] = display_label(dimension)
            rows.append(tmp)

    if not rows:
        raise ValueError("No MIT severity columns were found in the input CSV.")

    long_df = pd.concat(rows, ignore_index=True)
    long_df["rating"] = pd.to_numeric(long_df["rating"], errors="coerce")
    long_df = long_df.dropna(subset=["rating"])
    long_df["rating"] = long_df["rating"].astype(int)
    return long_df


def complete_rating_grid(
    freq_df: pd.DataFrame,
    group_cols: list[str],
    rating_levels: list[int],
) -> pd.DataFrame:
    groups = freq_df[group_cols].drop_duplicates()
    levels = pd.DataFrame({"rating": rating_levels})
    full_index = groups.merge(levels, how="cross")
    complete = full_index.merge(freq_df, on=group_cols + ["rating"], how="left")
    complete["freq"] = complete["freq"].fillna(0).astype(int)
    return complete


def aggregate_rating_frequencies(
    long_df: pd.DataFrame,
    group_cols: list[str],
    rating_levels: list[int],
) -> pd.DataFrame:
    freq = (
        long_df.groupby(group_cols + ["rating"], dropna=False)
        .size()
        .reset_index(name="freq")
    )
    return complete_rating_grid(freq, group_cols, rating_levels)


def calculate_aih(
    freq_df: pd.DataFrame,
    group_cols: list[str],
    rating_levels: list[int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    metric_rows = []
    curve_rows = []
    m = len(rating_levels)

    for group_key, group in freq_df.groupby(group_cols, dropna=False):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        group_values = dict(zip(group_cols, group_key))

        group = (
            group.set_index("rating")
            .reindex(rating_levels, fill_value=0)
            .rename_axis("rating")
            .reset_index()
        )
        total_freq = int(group["freq"].sum())
        if total_freq == 0:
            aih = np.nan
        else:
            p = group["freq"].to_numpy(dtype=float) / total_freq
            cumulative = np.cumsum(p)
            normalized_rank = np.arange(1, m + 1, dtype=float) / m
            x_vals = np.r_[0.0, cumulative]
            y_vals = np.r_[0.0, normalized_rank]
            aih = float(np.trapezoid(y=y_vals, x=x_vals))

            for rating, freq, pk, fk, rank in zip(
                group["rating"], group["freq"], p, cumulative, normalized_rank
            ):
                curve_rows.append(
                    {
                        **group_values,
                        "rating": int(rating),
                        "freq": int(freq),
                        "p_k": float(pk),
                        "F_k": float(fk),
                        "normalized_rank": float(rank),
                    }
                )

        metric_rows.append(
            {
                **group_values,
                "total_annotations": total_freq,
                "AIH": aih,
            }
        )

    metrics = pd.DataFrame(metric_rows)
    metrics = metrics.sort_values(group_cols + ["AIH"], ascending=[True] * len(group_cols) + [False])
    curves = pd.DataFrame(curve_rows)
    return metrics, curves


def write_outputs(input_csv: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_csv)
    long_df = build_long_severity_table(df)
    rating_levels = list(range(int(long_df["rating"].min()), int(long_df["rating"].max()) + 1))

    main_freq = aggregate_rating_frequencies(
        long_df,
        group_cols=["pathway", "harm_category"],
        rating_levels=rating_levels,
    )
    main_freq.to_csv(output_dir / "mit_harm_category_rating_frequencies.csv", index=False)

    main_metrics, main_curves = calculate_aih(
        main_freq,
        group_cols=["pathway", "harm_category"],
        rating_levels=rating_levels,
    )
    main_metrics = main_metrics.sort_values(["pathway", "AIH"], ascending=[True, False])
    main_metrics.to_csv(output_dir / "mit_aih_by_harm_category.csv", index=False)
    main_curves.to_csv(output_dir / "mit_aih_curve_points.csv", index=False)

    summary = {
        "incident_rows": len(df),
        "long_severity_rows": len(long_df),
        "rating_levels": rating_levels,
        "output_dir": str(output_dir),
    }
    pd.Series(summary).to_csv(output_dir / "mit_analysis_summary.csv", header=["value"])

    direct_top = main_metrics[main_metrics["pathway"] == "Direct"].head(10)
    print("Wrote MIT aggregate AIH outputs to", output_dir)
    print("\nTop direct MIT harm categories by AIH:")
    print(direct_top[["harm_category", "total_annotations", "AIH"]].to_string(index=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("MIT/input.csv"),
        help="Path to a local MIT AI Incident Tracker export CSV. The raw CSV is not committed.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("MIT/results"),
        help="Directory for generated aggregate MIT analysis outputs.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    write_outputs(args.input, args.output_dir)