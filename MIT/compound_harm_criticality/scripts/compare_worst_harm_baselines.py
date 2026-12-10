"""Compare MIT's Direct-only highest-severity field with the constructed baseline.

The compound-harm analysis uses the worse of each Direct/Indirect harm rating.
That construction is useful for the incident-level method, but it is not the
same as MIT's exported "Highest Severity Score (in any single category)",
which equals the maximum Direct rating in this export. This audit keeps the two
baselines separate and checks the cross-prior robust core against both.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd


OFFICIAL_COLUMN = "Highest Severity Score (in any single category)"


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=root / "AI_Incident_Tracker_Export_10-Jun-2026.csv",
    )
    parser.add_argument(
        "--results",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results",
    )
    return parser.parse_args()


def top_decile_with_cutoff_ties(values: pd.Series) -> tuple[float, pd.Series]:
    numeric = pd.to_numeric(values, errors="coerce")
    if numeric.isna().any():
        raise ValueError("Worst-harm baseline contains missing values in the analysis sample")
    top_k = math.ceil(0.10 * len(numeric))
    cutoff = float(np.sort(numeric.to_numpy(float))[-top_k])
    return cutoff, numeric >= cutoff


def append_workbook(path: Path, tables: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet[:31], index=False)


def main() -> None:
    args = parse_args()
    results = args.results.resolve()
    incidents = pd.read_csv(results / "incident_profiles.csv")
    core = pd.read_csv(results / "cross_scenario_robust_core.csv")

    raw = pd.read_csv(
        args.input.resolve(),
        usecols=["incident_id", OFFICIAL_COLUMN],
        low_memory=False,
    ).drop_duplicates("incident_id", keep="first")
    data = incidents.merge(raw, on="incident_id", how="left", validate="one_to_one")

    mit_cutoff, mit_selected = top_decile_with_cutoff_ties(data[OFFICIAL_COLUMN])
    constructed_cutoff, constructed_selected = top_decile_with_cutoff_ties(
        data["worst_harm_rating"]
    )
    core_ids = set(core["incident_id"].astype(int))
    mit_ids = set(data.loc[mit_selected, "incident_id"].astype(int))
    constructed_ids = set(data.loc[constructed_selected, "incident_id"].astype(int))

    membership = data[
        ["incident_id", "Year", "Domain", "worst_harm_rating", OFFICIAL_COLUMN]
    ].copy()
    membership = membership.rename(
        columns={
            "worst_harm_rating": "constructed_worse_direct_indirect_max",
            OFFICIAL_COLUMN: "mit_export_highest_direct_severity",
        }
    )
    membership["in_mit_direct_only_level4plus_set"] = membership["incident_id"].isin(mit_ids)
    membership["in_constructed_direct_indirect_level4plus_set"] = membership[
        "incident_id"
    ].isin(constructed_ids)
    membership["in_cross_priority_robust_core"] = membership["incident_id"].isin(core_ids)

    summary = pd.DataFrame(
        [
            {
                "measure": "analysis_incidents",
                "value": len(data),
                "note": "Complete cases used in the incident-level analysis.",
            },
            {
                "measure": "nominal_top_decile_size",
                "value": math.ceil(0.10 * len(data)),
                "note": "Cutoff ties are retained, so selected sets can be larger.",
            },
            {
                "measure": "mit_export_direct_only_cutoff",
                "value": mit_cutoff,
                "note": "MIT export field: Highest Severity Score (in any single category).",
            },
            {
                "measure": "mit_export_direct_only_selected_with_ties",
                "value": len(mit_ids),
                "note": "Incidents with exported Direct-only highest severity at least 4.",
            },
            {
                "measure": "constructed_direct_indirect_cutoff",
                "value": constructed_cutoff,
                "note": "Maximum of the ten worse-of-Direct/Indirect harm ratings.",
            },
            {
                "measure": "constructed_direct_indirect_selected_with_ties",
                "value": len(constructed_ids),
                "note": "Incidents with constructed worse-of-Direct/Indirect maximum at least 4.",
            },
            {
                "measure": "selected_by_both_baselines",
                "value": len(mit_ids & constructed_ids),
                "note": "Intersection of the two level-4-plus sets.",
            },
            {
                "measure": "constructed_only",
                "value": len(constructed_ids - mit_ids),
                "note": "Added only because an Indirect rating raises the constructed maximum.",
            },
            {
                "measure": "mit_direct_only_only",
                "value": len(mit_ids - constructed_ids),
                "note": "Should be zero because the construction takes the worse of Direct/Indirect.",
            },
            {
                "measure": "cross_priority_robust_core",
                "value": len(core_ids),
                "note": "Top-decile acceptability at least 0.90 in all four priority scenarios.",
            },
            {
                "measure": "robust_core_inside_mit_direct_only_set",
                "value": len(core_ids & mit_ids),
                "note": "Robust-core incidents also selected by MIT's Direct-only field.",
            },
            {
                "measure": "robust_core_inside_constructed_set",
                "value": len(core_ids & constructed_ids),
                "note": "Robust-core incidents also selected by the constructed baseline.",
            },
            {
                "measure": "baseline_set_jaccard",
                "value": len(mit_ids & constructed_ids) / len(mit_ids | constructed_ids),
                "note": "Intersection divided by union of the two selected sets.",
            },
        ]
    )

    summary.to_csv(results / "worst_harm_baseline_comparison.csv", index=False)
    membership.to_csv(results / "worst_harm_baseline_membership.csv", index=False)
    append_workbook(
        results / "mit_compound_harm_criticality.xlsx",
        {
            "worst_harm_baseline_compare": summary,
            "worst_harm_membership": membership,
        },
    )
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
