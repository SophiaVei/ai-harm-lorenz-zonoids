"""Sensitivity check that retains isolated MIT zeros by mapping them to level 1.

Run this after analyze_compound_harms.py. It never changes the primary
complete-case outputs; it adds clearly labelled sensitivity files and an Excel
sheet to the existing results workbook.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def load_core_module():
    module_path = Path(__file__).with_name("analyze_compound_harms.py")
    spec = importlib.util.spec_from_file_location("compound_core", module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=root / "results")
    parser.add_argument("--draws", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=20261127)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    core = load_core_module()
    metadata_cols = ["incident_id", "Year", "Domain", "EU AI Act Risk Classification"]
    usecols = metadata_cols + core.severity_columns("Direct") + core.severity_columns("Indirect")
    raw = pd.read_csv(args.input, usecols=usecols, low_memory=False).drop_duplicates("incident_id", keep="first")
    direct = raw[core.severity_columns("Direct")].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    indirect = raw[core.severity_columns("Indirect")].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    ratings = np.fmax(direct, indirect)
    ratings = np.clip(np.nan_to_num(ratings, nan=1.0), 1, 5).astype(int)

    sensitivity_incidents = core.make_incident_table(raw[metadata_cols].reset_index(drop=True), ratings)
    profiles, _, dominance = core.profile_and_dominance_analysis(sensitivity_incidents)
    smaa = core.run_smaa(sensitivity_incidents, args.draws, args.seed)
    sensitivity_gini = core.relative_distance_gini(sensitivity_incidents[core.PROFILE_COLUMNS].to_numpy(int))

    output = args.output.resolve()
    primary_smaa = pd.read_csv(output / "smaa_top10_acceptability.csv")
    primary_dominance = pd.read_csv(output / "dominance_summary.csv")
    primary = primary_smaa[["incident_id", "top_10pct_acceptability", "classification"]].rename(
        columns={
            "top_10pct_acceptability": "primary_acceptability",
            "classification": "primary_classification",
        }
    )
    mapped = smaa[["incident_id", "top_10pct_acceptability", "classification"]].rename(
        columns={
            "top_10pct_acceptability": "zero_mapped_acceptability",
            "classification": "zero_mapped_classification",
        }
    )
    comparison = primary.merge(mapped, on="incident_id", how="inner")
    correlation = float(
        spearmanr(comparison["primary_acceptability"], comparison["zero_mapped_acceptability"]).statistic
    )
    class_change = float(
        np.mean(comparison["primary_classification"] != comparison["zero_mapped_classification"])
    )
    primary_robust = set(comparison.loc[comparison["primary_acceptability"] >= 0.9, "incident_id"])
    mapped_robust = set(comparison.loc[comparison["zero_mapped_acceptability"] >= 0.9, "incident_id"])
    robust_union = primary_robust | mapped_robust
    robust_jaccard = len(primary_robust & mapped_robust) / len(robust_union) if robust_union else 1.0

    rows = [
        {"measure": "primary_complete_case_incidents", "value": len(primary_smaa)},
        {"measure": "zero_mapped_incidents", "value": len(sensitivity_incidents)},
        {"measure": "zero_mapped_unique_profiles", "value": len(profiles)},
        {"measure": "common_incidents_compared", "value": len(comparison)},
        {"measure": "acceptability_spearman", "value": correlation},
        {"measure": "robust_top_decile_set_jaccard", "value": robust_jaccard},
        {"measure": "share_changing_acceptability_class", "value": class_change},
        {"measure": "zero_mapped_relative_distance_gini", "value": sensitivity_gini},
    ]
    primary_dom = primary_dominance.set_index("relation")["share_of_all_unordered_pairs"]
    mapped_dom = dominance.set_index("relation")["share_of_all_unordered_pairs"]
    for relation in primary_dom.index:
        rows.append({"measure": f"primary_pair_share__{relation}", "value": primary_dom[relation]})
    for relation in mapped_dom.index:
        rows.append({"measure": f"zero_mapped_pair_share__{relation}", "value": mapped_dom[relation]})
    summary = pd.DataFrame(rows)

    excluded_ids = set(pd.read_csv(output / "excluded_incidents.csv")["incident_id"].astype(int))
    added = smaa.loc[smaa["incident_id"].astype(int).isin(excluded_ids)].copy()
    summary.to_csv(output / "zero_mapping_sensitivity.csv", index=False)
    added.to_csv(output / "zero_mapped_previously_excluded_incidents.csv", index=False)
    workbook = output / "mit_compound_harm_criticality.xlsx"
    with pd.ExcelWriter(workbook, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        summary.to_excel(writer, sheet_name="zero_mapping_sensitivity", index=False)
        added.to_excel(writer, sheet_name="zero_mapped_excluded", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
