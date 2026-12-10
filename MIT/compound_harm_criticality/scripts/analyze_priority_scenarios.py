"""Substantive-sample and multi-prior robustness analysis.

This script addresses two limitations of the first run:

1. Pairwise dominance is reported for all incidents and for two substantively
   relevant restricted samples (at least one level-3 or level-4 harm).
2. Top-decile acceptability is repeated under four explicit Dirichlet priors
   over the normalized threshold increments w2..w5.

The priors are stress-test scenarios, not estimates of social preferences.
All have the same concentration (sum alpha = 4), so their main difference is
the expected allocation of weight across severity transitions.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


SCENARIOS = {
    "Uniform increments": np.array([1.0, 1.0, 1.0, 1.0]),
    "Breadth-oriented": np.array([2.0, 0.8, 0.6, 0.6]),
    "Severity gradient": np.array([0.4, 0.8, 1.2, 1.6]),
    "Catastrophic-oriented": np.array([0.4, 0.4, 0.8, 2.4]),
}
COLORS = {
    "Uniform increments": "#2678B8",
    "Breadth-oriented": "#2A9D67",
    "Severity gradient": "#F28E2B",
    "Catastrophic-oriented": "#D84A4A",
}
PROFILE_COLUMNS = ["c2", "c3", "c4", "c5"]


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
    parser.add_argument("--results", type=Path, default=root / "results")
    parser.add_argument("--draws", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20261128)
    return parser.parse_args()


def acceptability(
    counts: np.ndarray,
    alpha: np.ndarray,
    draws: int,
    seed: int,
    top_fraction: float = 0.10,
    chunk_size: int = 2_000,
) -> np.ndarray:
    n = len(counts)
    top_k = math.ceil(top_fraction * n)
    rng = np.random.default_rng(seed)
    result = np.zeros(n, dtype=float)
    for start in range(0, draws, chunk_size):
        m = min(chunk_size, draws - start)
        weights = rng.dirichlet(alpha, size=m)
        scores = counts @ weights.T
        cutoff = np.partition(scores, n - top_k, axis=0)[n - top_k, :]
        above = scores > cutoff
        tied = np.isclose(scores, cutoff[None, :], rtol=0.0, atol=1e-12)
        remaining = top_k - above.sum(axis=0)
        tied_count = tied.sum(axis=0)
        fractional_tie = np.divide(
            remaining,
            tied_count,
            out=np.zeros_like(remaining, dtype=float),
            where=tied_count > 0,
        )
        result += above.sum(axis=1) + (tied * fractional_tie[None, :]).sum(axis=1)
    return result / draws


def scenario_definition_table(draws: int) -> pd.DataFrame:
    rows = []
    for name, alpha in SCENARIOS.items():
        mean = alpha / alpha.sum()
        rows.append(
            {
                "scenario": name,
                "alpha_w2": alpha[0],
                "alpha_w3": alpha[1],
                "alpha_w4": alpha[2],
                "alpha_w5": alpha[3],
                "expected_w2": mean[0],
                "expected_w3": mean[1],
                "expected_w4": mean[2],
                "expected_w5": mean[3],
                "dirichlet_concentration": alpha.sum(),
                "draws": draws,
                "interpretation": {
                    "Uniform increments": "Symmetric reference over severity transitions.",
                    "Breadth-oriented": "Emphasizes the transition from Negligible to Minor.",
                    "Severity gradient": "Expected weight rises monotonically with severity.",
                    "Catastrophic-oriented": "Places 60% expected weight on the Catastrophic transition.",
                }[name],
            }
        )
    return pd.DataFrame(rows)


def restricted_pair_analysis(core, incidents: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    samples = {
        "All complete incidents": incidents,
        "At least one Substantial harm (c3 >= 1)": incidents.loc[incidents["c3"] >= 1],
        "At least one Severe harm (c4 >= 1)": incidents.loc[incidents["c4"] >= 1],
    }
    pair_rows = []
    tipping_rows = []
    for sample, data in samples.items():
        _, profile_pairs, summary = core.profile_and_dominance_analysis(data)
        indexed = summary.set_index("relation")
        comparable = float(indexed.loc["strictly dominance-comparable (combined)", "share_of_all_unordered_pairs"])
        incomparable = float(indexed.loc["incomparable", "share_of_all_unordered_pairs"])
        tied = float(indexed.loc["same threshold profile", "share_of_all_unordered_pairs"])
        pair_rows.append(
            {
                "sample": sample,
                "n_incidents": len(data),
                "n_unordered_pairs": len(data) * (len(data) - 1) // 2,
                "dominance_comparable_share": comparable,
                "incomparable_share": incomparable,
                "same_profile_share": tied,
            }
        )

        incomparable_pairs = profile_pairs.loc[profile_pairs["relation"] == "incomparable"].copy()
        represented = incomparable_pairs["incident_pair_count"].sum()
        less_supported = np.minimum(
            incomparable_pairs["priority_share_favoring_a"],
            incomparable_pairs["priority_share_favoring_b"],
        )
        near_even = less_supported >= 0.40
        exact_even = np.isclose(
            incomparable_pairs["priority_share_favoring_a"], 0.5, rtol=0.0, atol=1e-12
        )
        tipping_rows.append(
            {
                "sample": sample,
                "distinct_incomparable_profile_pairs": len(incomparable_pairs),
                "represented_incomparable_incident_pairs": int(represented),
                "represented_pairs_with_40_to_50pct_less_supported_share": int(
                    incomparable_pairs.loc[near_even, "incident_pair_count"].sum()
                ),
                "share_near_even_weighted_by_incident_pairs": (
                    incomparable_pairs.loc[near_even, "incident_pair_count"].sum() / represented
                    if represented
                    else np.nan
                ),
                "represented_pairs_exactly_50_50": int(
                    incomparable_pairs.loc[exact_even, "incident_pair_count"].sum()
                ),
                "share_exactly_50_50_weighted_by_incident_pairs": (
                    incomparable_pairs.loc[exact_even, "incident_pair_count"].sum() / represented
                    if represented
                    else np.nan
                ),
                "share_exactly_50_50_unweighted_profile_pairs": float(exact_even.mean()),
            }
        )
    return pd.DataFrame(pair_rows), pd.DataFrame(tipping_rows)


def scenario_analysis(
    incidents: pd.DataFrame, draws: int, seed: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    counts = incidents[PROFILE_COLUMNS].to_numpy(float)
    wide = incidents[["incident_id", "Year", "Domain", "threshold_profile", *PROFILE_COLUMNS]].copy()
    robust_sets: dict[str, set[int]] = {}
    long_parts = []
    for index, (name, alpha) in enumerate(SCENARIOS.items()):
        values = acceptability(counts, alpha, draws, seed + index)
        column = (
            name.lower().replace(" ", "_").replace("-", "_") + "_top10_acceptability"
        )
        wide[column] = values
        robust = values >= 0.90
        robust_sets[name] = set(incidents.loc[robust, "incident_id"].astype(int))
        part = incidents[["incident_id", "threshold_profile", *PROFILE_COLUMNS]].copy()
        part.insert(0, "scenario", name)
        part["top10_acceptability"] = values
        part["classification"] = np.select(
            [values >= 0.90, values >= 0.10],
            ["robust top-decile", "priority-sensitive"],
            default="rarely top-decile",
        )
        long_parts.append(part)

    names = list(SCENARIOS)
    overlap_rows = []
    for a, b in combinations(names, 2):
        intersection = robust_sets[a] & robust_sets[b]
        union = robust_sets[a] | robust_sets[b]
        overlap_rows.append(
            {
                "scenario_a": a,
                "scenario_b": b,
                "robust_a": len(robust_sets[a]),
                "robust_b": len(robust_sets[b]),
                "intersection": len(intersection),
                "union": len(union),
                "jaccard": len(intersection) / len(union) if union else 1.0,
            }
        )

    common = set.intersection(*robust_sets.values())
    union = set.union(*robust_sets.values())
    constructed_worst = set(
        incidents.loc[incidents["worst_harm_rating"] >= 4, "incident_id"].astype(int)
    )
    uniform_only_additions = robust_sets["Uniform increments"] - constructed_worst
    core = incidents.loc[incidents["incident_id"].astype(int).isin(common)].copy()
    core["robust_in_all_scenarios"] = True
    core["in_constructed_worst_harm_set"] = core["incident_id"].astype(int).isin(constructed_worst)

    summary_rows = [
        {"measure": "constructed_worst_harm_set", "value": len(constructed_worst)},
        {"measure": "robust_in_every_priority_scenario", "value": len(common)},
        {"measure": "robust_in_at_least_one_priority_scenario", "value": len(union)},
        {"measure": "cross_scenario_intersection_over_union", "value": len(common) / len(union)},
        {"measure": "common_robust_inside_constructed_worst_set", "value": len(common & constructed_worst)},
        {"measure": "common_robust_outside_constructed_worst_set", "value": len(common - constructed_worst)},
        {"measure": "constructed_worst_not_common_robust", "value": len(constructed_worst - common)},
        {"measure": "uniform_robust_outside_constructed_worst", "value": len(uniform_only_additions)},
    ]
    for name in names:
        summary_rows.extend(
            [
                {"measure": f"robust_count__{name}", "value": len(robust_sets[name])},
                {
                    "measure": f"uniform_additions_remaining_robust__{name}",
                    "value": len(uniform_only_additions & robust_sets[name]),
                },
            ]
        )
    summary = pd.DataFrame(summary_rows)
    return wide, pd.concat(long_parts, ignore_index=True), pd.DataFrame(overlap_rows), core, summary


def save_figure(fig: plt.Figure, stem: Path) -> None:
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_restricted_pairs(table: pd.DataFrame, plots: Path) -> None:
    labels = ["All incidents", "At least one Substantial", "At least one Severe"]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    left = np.zeros(len(table))
    for col, label, color in [
        ("dominance_comparable_share", "Dominance-comparable", "#2678B8"),
        ("incomparable_share", "Priority-dependent", "#F28E2B"),
        ("same_profile_share", "Same profile", "#AAB2BF"),
    ]:
        values = table[col].to_numpy(float)
        ax.barh(labels, values, left=left, label=label, color=color)
        for y, (start, value) in enumerate(zip(left, values)):
            if value >= 0.05:
                ax.text(start + value / 2, y, f"{value:.1%}", ha="center", va="center", fontsize=10)
        left += values
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of unordered incident pairs")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#D8DEE8", linewidth=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_figure(fig, plots / "restricted_sample_pair_comparability")


def plot_scenario_counts(summary: pd.DataFrame, plots: Path) -> None:
    lookup = summary.set_index("measure")["value"]
    names = list(SCENARIOS)
    values = [lookup[f"robust_count__{name}"] for name in names]
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    bars = ax.barh(names[::-1], values[::-1], color=[COLORS[n] for n in names[::-1]])
    for bar, value in zip(bars, values[::-1]):
        ax.text(value + 1, bar.get_y() + bar.get_height() / 2, f"{int(value)}", va="center")
    common = int(lookup["robust_in_every_priority_scenario"])
    ax.axvline(common, color="#172033", linestyle="--", linewidth=1.3, label=f"Common core: {common}")
    ax.set_xlabel("Incidents with top-decile acceptability >= 0.90")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#D8DEE8", linewidth=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_figure(fig, plots / "robust_incidents_across_priority_scenarios")


def plot_overlap(overlap: pd.DataFrame, plots: Path) -> None:
    names = list(SCENARIOS)
    matrix = np.eye(len(names))
    index = {name: i for i, name in enumerate(names)}
    for row in overlap.itertuples(index=False):
        i, j = index[row.scenario_a], index[row.scenario_b]
        matrix[i, j] = matrix[j, i] = row.jaccard
    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    image = ax.imshow(matrix, vmin=0, vmax=1, cmap="Blues")
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center", color="white" if matrix[i, j] > 0.55 else "#172033")
    ax.set_xticks(range(len(names)), names, rotation=28, ha="right")
    ax.set_yticks(range(len(names)), names)
    fig.colorbar(image, ax=ax, label="Jaccard overlap", fraction=0.046)
    fig.tight_layout()
    save_figure(fig, plots / "priority_scenario_robust_set_overlap")


def append_workbook(path: Path, tables: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet[:31], index=False)


def main() -> None:
    args = parse_args()
    results = args.results.resolve()
    plots = results / "plots"
    plots.mkdir(parents=True, exist_ok=True)
    core = load_core_module()
    incidents = pd.read_csv(results / "incident_profiles.csv")

    definitions = scenario_definition_table(args.draws)
    restricted, tipping = restricted_pair_analysis(core, incidents)
    wide, long, overlap, common_core, summary = scenario_analysis(
        incidents, args.draws, args.seed
    )

    tables = {
        "priority_scenario_definitions": definitions,
        "restricted_pair_comparisons": restricted,
        "restricted_tipping_summary": tipping,
        "priority_scenario_acceptability": wide,
        "priority_scenario_long": long,
        "priority_scenario_overlap": overlap,
        "cross_scenario_robust_core": common_core,
        "substantive_robustness_summary": summary,
    }
    for name, table in tables.items():
        table.to_csv(results / f"{name}.csv", index=False)
    append_workbook(results / "mit_compound_harm_criticality.xlsx", tables)

    plot_restricted_pairs(restricted, plots)
    plot_scenario_counts(summary, plots)
    plot_overlap(overlap, plots)

    machine_summary = {
        row.measure: float(row.value) for row in summary.itertuples(index=False)
    }
    machine_summary["scenario_expected_weights"] = {
        row.scenario: [row.expected_w2, row.expected_w3, row.expected_w4, row.expected_w5]
        for row in definitions.itertuples(index=False)
    }
    (results / "substantive_robustness_summary.json").write_text(
        json.dumps(machine_summary, indent=2), encoding="utf-8"
    )
    print(summary.to_string(index=False))
    print("\nRestricted samples:\n", restricted.to_string(index=False))
    print("\nScenario overlap:\n", overlap.to_string(index=False))


if __name__ == "__main__":
    main()
