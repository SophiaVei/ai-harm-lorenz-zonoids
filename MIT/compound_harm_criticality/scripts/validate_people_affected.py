"""Secondary validation against MIT's estimated people-affected fields.

The four MIT count fields may overlap and include inferred estimates. To avoid
double counting, the validation proxy is their row-wise maximum, not their sum.
This is an exploratory external-severity check, not a media-attention measure.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


PEOPLE_COLUMNS = [
    "Total people reportedly harmed",
    "Total people inferred harmed",
    "Total people reportedly exposed to risk",
    "Total people inferred exposed to risk",
]


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=root / "results")
    return parser.parse_args()


def top_with_ties(values: pd.Series, fraction: float = 0.10) -> pd.Series:
    k = int(np.ceil(fraction * len(values)))
    cutoff = float(np.sort(values.to_numpy(float))[-k])
    return values >= cutoff


def main() -> None:
    args = parse_args()
    output = args.output.resolve()
    raw = pd.read_csv(
        args.input,
        usecols=["incident_id", *PEOPLE_COLUMNS],
        low_memory=False,
    ).drop_duplicates("incident_id", keep="first")
    for col in PEOPLE_COLUMNS:
        raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0).clip(lower=0)
    raw["people_affected_proxy"] = raw[PEOPLE_COLUMNS].max(axis=1)
    raw["log1p_people_affected_proxy"] = np.log1p(raw["people_affected_proxy"])

    incidents = pd.read_csv(output / "incident_profiles.csv")
    smaa = pd.read_csv(output / "smaa_top10_acceptability.csv")
    data = incidents.merge(
        smaa[["incident_id", "top_10pct_acceptability", "classification"]],
        on="incident_id",
        how="left",
    ).merge(raw[["incident_id", "people_affected_proxy", "log1p_people_affected_proxy"]], on="incident_id", how="left")

    measures = [
        "worst_harm_rating",
        "severe_harm_types_c4",
        "cumulative_threshold_burden",
        "topsis_equal_weight",
        "top_10pct_acceptability",
    ]
    rows = []
    for measure in measures:
        result = spearmanr(data[measure], data["people_affected_proxy"])
        rows.append(
            {
                "severity_measure": measure,
                "spearman_with_people_affected_proxy": float(result.statistic),
                "p_value": float(result.pvalue),
                "n_incidents": len(data),
            }
        )
    correlations = pd.DataFrame(rows).sort_values("spearman_with_people_affected_proxy", ascending=False)

    people_top = set(data.loc[top_with_ties(data["people_affected_proxy"]), "incident_id"].astype(int))
    overlap_rows = []
    for measure in measures:
        severity_top = set(data.loc[top_with_ties(data[measure]), "incident_id"].astype(int))
        union = people_top | severity_top
        overlap_rows.append(
            {
                "severity_measure": measure,
                "people_proxy_top_count_with_ties": len(people_top),
                "severity_top_count_with_ties": len(severity_top),
                "intersection": len(people_top & severity_top),
                "jaccard": len(people_top & severity_top) / len(union) if union else 1.0,
            }
        )
    overlap = pd.DataFrame(overlap_rows).sort_values("jaccard", ascending=False)

    correlations.to_csv(output / "people_affected_validation_correlations.csv", index=False)
    overlap.to_csv(output / "people_affected_top10_overlap.csv", index=False)
    data[
        [
            "incident_id",
            "threshold_profile",
            "people_affected_proxy",
            "log1p_people_affected_proxy",
            *measures,
            "classification",
        ]
    ].to_csv(output / "people_affected_validation_incidents.csv", index=False)

    workbook = output / "mit_compound_harm_criticality.xlsx"
    with pd.ExcelWriter(workbook, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        correlations.to_excel(writer, sheet_name="people_validation_corr", index=False)
        overlap.to_excel(writer, sheet_name="people_validation_top10", index=False)

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    plot = correlations.sort_values("spearman_with_people_affected_proxy")
    labels = [label.replace("_", " ") for label in plot["severity_measure"]]
    ax.barh(labels, plot["spearman_with_people_affected_proxy"], color="#2678B8")
    ax.set_xlabel("Spearman correlation with people-affected proxy")
    ax.set_xlim(0, max(0.35, plot["spearman_with_people_affected_proxy"].max() + 0.05))
    ax.grid(axis="x", color="#D8DEE8", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    plots = output / "plots"
    fig.savefig(plots / "people_affected_validation.pdf", bbox_inches="tight")
    fig.savefig(plots / "people_affected_validation.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(correlations.to_string(index=False))
    print("\nTop-decile overlap:\n", overlap.to_string(index=False))


if __name__ == "__main__":
    main()
