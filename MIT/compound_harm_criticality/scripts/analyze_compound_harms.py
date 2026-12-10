"""Incident-level compound-harm analysis for the MIT AI Incident Tracker.

This script intentionally does not alter or replace the grouped severity-level
2^5 zonoid analysis. Here, incidents are the observational units and the four
nested threshold counts c2..c5 are the ordinally valid sufficient summaries for
all monotone additive severity utilities.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.spatial import ConvexHull, QhullError
from scipy.stats import spearmanr
from sklearn.decomposition import PCA


HARM_TYPES = [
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
THRESHOLDS = (2, 3, 4, 5)
PROFILE_COLUMNS = [f"c{k}" for k in THRESHOLDS]
RNG_SEED = 20261126
COLORS = {
    "blue": "#2678B8",
    "green": "#2A9D67",
    "orange": "#F28E2B",
    "red": "#D84A4A",
    "ink": "#172033",
    "muted": "#6B7280",
    "grid": "#D8DEE8",
}


def parse_args() -> argparse.Namespace:
    here = Path(__file__).resolve()
    default_results = here.parents[1] / "results"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Raw MIT CSV export")
    parser.add_argument("--output", type=Path, default=default_results)
    parser.add_argument(
        "--attention",
        type=Path,
        default=None,
        help="Optional CSV/XLSX with incident_id and verified AIID report_count",
    )
    parser.add_argument("--draws", type=int, default=100_000)
    parser.add_argument("--noise-replicates", type=int, default=20)
    parser.add_argument("--noise-draws", type=int, default=2_000)
    parser.add_argument("--seed", type=int, default=RNG_SEED)
    return parser.parse_args()


def severity_columns(pathway: str) -> list[str]:
    return [f"{harm}_Severity_{pathway}" for harm in HARM_TYPES]


def profile_label(values: np.ndarray | tuple[int, ...]) -> str:
    return "(" + ",".join(str(int(v)) for v in values) + ")"


def build_threshold_counts(ratings: np.ndarray) -> np.ndarray:
    return np.column_stack([(ratings >= k).sum(axis=1) for k in THRESHOLDS]).astype(int)


def load_and_prepare(path: Path) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame, pd.DataFrame]:
    metadata = ["incident_id", "Year", "Domain", "EU AI Act Risk Classification"]
    usecols = metadata + severity_columns("Direct") + severity_columns("Indirect")
    raw = pd.read_csv(path, usecols=usecols, low_memory=False)

    duplicate_mask = raw.duplicated("incident_id", keep=False)
    duplicate_ids = sorted(raw.loc[duplicate_mask, "incident_id"].astype(int).unique().tolist())
    dedup = raw.drop_duplicates("incident_id", keep="first").copy()

    direct = dedup[severity_columns("Direct")].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    indirect = dedup[severity_columns("Indirect")].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    ratings = np.fmax(direct, indirect)
    complete = np.isfinite(ratings).all(axis=1) & (ratings >= 1).all(axis=1) & (ratings <= 5).all(axis=1)

    invalid_rows = []
    for idx in np.flatnonzero(~complete):
        bad_harms = [
            HARM_TYPES[j].replace("_", " ")
            for j, value in enumerate(ratings[idx])
            if not np.isfinite(value) or value < 1 or value > 5
        ]
        invalid_rows.append(
            {
                "incident_id": int(dedup.iloc[idx]["incident_id"]),
                "issue": "worse-of-Direct/Indirect rating outside 1..5",
                "affected_harm_types": "; ".join(bad_harms),
                "main_analysis_action": "excluded",
                "sensitivity_action": "0 mapped to 1",
            }
        )

    main = dedup.loc[complete, metadata].reset_index(drop=True)
    main_ratings = ratings[complete].astype(int)

    audit_rows = [
        {"item": "raw_rows", "value": len(raw), "detail": "Rows in the supplied export"},
        {
            "item": "unique_incidents",
            "value": dedup["incident_id"].nunique(),
            "detail": "Unique incident_id after deduplication",
        },
        {
            "item": "duplicate_rows_removed",
            "value": len(raw) - len(dedup),
            "detail": f"Duplicate incident_id values: {duplicate_ids}",
        },
        {
            "item": "complete_case_incidents",
            "value": int(complete.sum()),
            "detail": "All ten worse-of-Direct/Indirect ratings are in 1..5",
        },
        {
            "item": "excluded_from_primary",
            "value": int((~complete).sum()),
            "detail": "Listed in excluded_incidents.csv",
        },
    ]
    audit = pd.DataFrame(audit_rows)
    excluded = pd.DataFrame(invalid_rows)
    return main, main_ratings, audit, excluded


def topsis_score(matrix: np.ndarray) -> np.ndarray:
    x = matrix.astype(float)
    denom = np.sqrt((x * x).sum(axis=0))
    normalized = np.divide(x, denom, out=np.zeros_like(x), where=denom > 0)
    weighted = normalized / x.shape[1]
    ideal = weighted.max(axis=0)
    anti = weighted.min(axis=0)
    d_ideal = np.linalg.norm(weighted - ideal, axis=1)
    d_anti = np.linalg.norm(weighted - anti, axis=1)
    return np.divide(d_anti, d_ideal + d_anti, out=np.zeros_like(d_anti), where=(d_ideal + d_anti) > 0)


def make_incident_table(metadata: pd.DataFrame, ratings: np.ndarray) -> pd.DataFrame:
    counts = build_threshold_counts(ratings)
    out = metadata.copy()
    for j, col in enumerate(PROFILE_COLUMNS):
        out[col] = counts[:, j]
    out["threshold_profile"] = [profile_label(row) for row in counts]
    out["worst_harm_rating"] = ratings.max(axis=1)
    out["severe_harm_types_c4"] = counts[:, 2]
    out["cumulative_threshold_burden"] = counts.sum(axis=1)
    out["ordinal_sum_baseline"] = ratings.sum(axis=1)
    out["topsis_equal_weight"] = topsis_score(counts)
    out["compound_level_4_plus"] = counts[:, 2] >= 2
    return out


def dominates(a: np.ndarray, b: np.ndarray) -> bool:
    return bool(np.all(a >= b) and np.any(a > b))


def priority_share_a(difference: np.ndarray) -> float:
    """Exact simplex-volume share for difference dot w > 0, w >= 0, sum(w)=1."""
    d = np.asarray(difference, dtype=float)
    if np.allclose(d, 0):
        return 0.5
    if np.min(d) >= 0:
        return 1.0
    if np.max(d) <= 0:
        return 0.0

    # Coordinates (w2, w3, w4), with w5 = 1 - w2 - w3 - w4.
    vertices = np.array(
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [0.0, 0.0, 0.0]]
    )
    points: list[np.ndarray] = [vertices[i] for i in range(4) if d[i] >= 0]
    for i, j in combinations(range(4), 2):
        if d[i] * d[j] < 0:
            t = d[i] / (d[i] - d[j])
            points.append(vertices[i] + t * (vertices[j] - vertices[i]))
    points_array = np.unique(np.round(np.asarray(points), 14), axis=0)
    if len(points_array) < 4 or np.linalg.matrix_rank(points_array[1:] - points_array[0]) < 3:
        return 0.0
    try:
        volume = ConvexHull(points_array).volume
    except QhullError:
        return 0.0
    return float(np.clip(volume / (1.0 / 6.0), 0.0, 1.0))


def one_parameter_break_even(difference: np.ndarray) -> tuple[float | None, str]:
    """Break-even r for u=(0,1/3,2/3,1,r), restricted to r >= 1."""
    d = np.asarray(difference, dtype=float)
    base = float(d[:3].sum() / 3.0)
    slope = float(d[3])
    if math.isclose(slope, 0.0):
        if math.isclose(base, 0.0):
            return None, "tied for every r"
        return None, "no tipping point; ordering is constant"
    root = 1.0 - base / slope
    if root < 1.0:
        return None, "algebraic crossing lies outside r >= 1"
    return root, "valid only for u=(0,1/3,2/3,1,r)"


def pareto_layers(profiles: np.ndarray) -> np.ndarray:
    remaining = set(range(len(profiles)))
    layers = np.zeros(len(profiles), dtype=int)
    layer = 1
    while remaining:
        frontier = [
            i
            for i in remaining
            if not any(dominates(profiles[j], profiles[i]) for j in remaining if j != i)
        ]
        for i in frontier:
            layers[i] = layer
        remaining.difference_update(frontier)
        layer += 1
    return layers


def profile_and_dominance_analysis(
    incidents: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    counts = incidents[PROFILE_COLUMNS].to_numpy(int)
    counter = Counter(map(tuple, counts))
    profiles = np.array(sorted(counter.keys(), reverse=True), dtype=int)
    multiplicities = np.array([counter[tuple(p)] for p in profiles], dtype=int)
    layers = pareto_layers(profiles)

    profile_rows = []
    for profile, n, layer in zip(profiles, multiplicities, layers):
        row = {col: int(value) for col, value in zip(PROFILE_COLUMNS, profile)}
        row.update(
            {
                "threshold_profile": profile_label(profile),
                "incident_count": int(n),
                "pareto_layer": int(layer),
                "nondominated": bool(layer == 1),
            }
        )
        profile_rows.append(row)
    profile_table = pd.DataFrame(profile_rows)

    relation_counts = Counter()
    pair_rows = []
    for i, j in combinations(range(len(profiles)), 2):
        a, b = profiles[i], profiles[j]
        weighted_pairs = int(multiplicities[i] * multiplicities[j])
        if dominates(a, b):
            relation = "A dominates B"
        elif dominates(b, a):
            relation = "B dominates A"
        else:
            relation = "incomparable"
        relation_counts[relation] += weighted_pairs
        difference = a - b
        share_a = priority_share_a(difference)
        break_even, break_note = one_parameter_break_even(difference)
        pair_rows.append(
            {
                "profile_a": profile_label(a),
                "profile_b": profile_label(b),
                "incidents_with_profile_a": int(multiplicities[i]),
                "incidents_with_profile_b": int(multiplicities[j]),
                "incident_pair_count": weighted_pairs,
                "relation": relation,
                "difference_c2": int(difference[0]),
                "difference_c3": int(difference[1]),
                "difference_c4": int(difference[2]),
                "difference_c5": int(difference[3]),
                "decision_boundary": (
                    f"{difference[0]}*w2 + {difference[1]}*w3 + "
                    f"{difference[2]}*w4 + {difference[3]}*w5 = 0"
                ),
                "priority_share_favoring_a": share_a,
                "priority_share_favoring_b": 1.0 - share_a,
                "one_parameter_break_even_r": break_even,
                "one_parameter_note": break_note,
            }
        )

    tied_pairs = int(sum(n * (n - 1) // 2 for n in multiplicities))
    relation_counts["same threshold profile"] = tied_pairs
    total_pairs = len(incidents) * (len(incidents) - 1) // 2
    summary_rows = []
    for relation in ["A dominates B", "B dominates A", "incomparable", "same threshold profile"]:
        count = int(relation_counts[relation])
        summary_rows.append(
            {
                "relation": relation,
                "incident_pair_count": count,
                "share_of_all_unordered_pairs": count / total_pairs,
            }
        )
    comparable = relation_counts["A dominates B"] + relation_counts["B dominates A"]
    summary_rows.append(
        {
            "relation": "strictly dominance-comparable (combined)",
            "incident_pair_count": int(comparable),
            "share_of_all_unordered_pairs": comparable / total_pairs,
        }
    )
    return profile_table, pd.DataFrame(pair_rows), pd.DataFrame(summary_rows)


def baseline_analysis(incidents: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    methods = {
        "Worst harm": "worst_harm_rating",
        "Severe-count (c4)": "severe_harm_types_c4",
        "Cumulative threshold burden": "cumulative_threshold_burden",
        "Equal-weight TOPSIS": "topsis_equal_weight",
    }
    ranking_parts = []
    selected: dict[str, set[int]] = {}
    n = len(incidents)
    top_k = math.ceil(0.10 * n)
    for method, col in methods.items():
        values = incidents[col].astype(float)
        ranks = values.rank(method="min", ascending=False).astype(int)
        cutoff = float(np.sort(values.to_numpy())[-top_k])
        include = values >= cutoff
        selected[method] = set(incidents.loc[include, "incident_id"].astype(int))
        part = incidents[["incident_id", "Year", "Domain", "threshold_profile", *PROFILE_COLUMNS]].copy()
        part.insert(0, "method", method)
        part["score"] = values
        part["rank_with_ties"] = ranks
        part["top_decile_with_cutoff_ties"] = include
        part["nominal_top_decile_size"] = top_k
        part["selected_count_with_ties"] = int(include.sum())
        ranking_parts.append(part.sort_values(["rank_with_ties", "incident_id"]))

    overlap_rows = []
    for a, b in combinations(methods, 2):
        intersection = selected[a] & selected[b]
        union = selected[a] | selected[b]
        overlap_rows.append(
            {
                "method_a": a,
                "method_b": b,
                "selected_a": len(selected[a]),
                "selected_b": len(selected[b]),
                "intersection": len(intersection),
                "jaccard": len(intersection) / len(union) if union else 1.0,
            }
        )

    score_frame = pd.DataFrame({name: incidents[col] for name, col in methods.items()})
    corr = score_frame.corr(method="spearman")
    corr.index.name = "method"
    return pd.concat(ranking_parts, ignore_index=True), pd.DataFrame(overlap_rows), corr.reset_index()


def smaa_acceptability(
    counts: np.ndarray,
    draws: int,
    rng: np.random.Generator,
    top_fraction: float = 0.10,
    chunk_size: int = 2_000,
) -> tuple[np.ndarray, np.ndarray]:
    n = len(counts)
    top_k = math.ceil(top_fraction * n)
    accept = np.zeros(n, dtype=float)
    mean_weight = np.zeros(4, dtype=float)
    completed = 0
    while completed < draws:
        m = min(chunk_size, draws - completed)
        weights = rng.dirichlet(np.ones(4), size=m)
        mean_weight += weights.sum(axis=0)
        scores = counts @ weights.T
        kth = np.partition(scores, n - top_k, axis=0)[n - top_k, :]
        above = scores > kth
        tied = np.isclose(scores, kth[None, :], rtol=0.0, atol=1e-12)
        slots = top_k - above.sum(axis=0)
        tie_count = tied.sum(axis=0)
        fractions = np.divide(slots, tie_count, out=np.zeros_like(slots, dtype=float), where=tie_count > 0)
        accept += above.sum(axis=1) + (tied * fractions[None, :]).sum(axis=1)
        completed += m
    return accept / draws, mean_weight / draws


def classify_acceptability(value: float) -> str:
    if value >= 0.90:
        return "robust top-decile"
    if value >= 0.10:
        return "priority-sensitive"
    return "rarely top-decile"


def run_smaa(incidents: pd.DataFrame, draws: int, seed: int) -> pd.DataFrame:
    counts = incidents[PROFILE_COLUMNS].to_numpy(float)
    rng = np.random.default_rng(seed)
    accept, mean_weight = smaa_acceptability(counts, draws, rng)
    out = incidents[["incident_id", "Year", "Domain", "threshold_profile", *PROFILE_COLUMNS]].copy()
    out["top_10pct_acceptability"] = accept
    out["monte_carlo_standard_error"] = np.sqrt(accept * (1.0 - accept) / draws)
    out["classification"] = [classify_acceptability(v) for v in accept]
    out["draws"] = draws
    for col, value in zip(["mean_w2", "mean_w3", "mean_w4", "mean_w5"], mean_weight):
        out[col] = value
    return out.sort_values(["top_10pct_acceptability", "incident_id"], ascending=[False, True])


def perturb_adjacent(ratings: np.ndarray, probability: float, rng: np.random.Generator) -> np.ndarray:
    perturbed = ratings.copy()
    change = rng.random(ratings.shape) < probability
    direction = rng.choice(np.array([-1, 1]), size=ratings.shape)
    perturbed[change] = np.clip(perturbed[change] + direction[change], 1, 5)
    return perturbed


def noise_sensitivity(
    ratings: np.ndarray,
    baseline_acceptability: np.ndarray,
    replicates: int,
    draws: int,
    seed: int,
) -> pd.DataFrame:
    rows = []
    baseline_robust = set(np.flatnonzero(baseline_acceptability >= 0.90))
    for probability in (0.10, 0.20):
        correlations = []
        robust_jaccards = []
        class_changes = []
        for replicate in range(replicates):
            rng = np.random.default_rng(seed + int(probability * 1000) + replicate)
            changed = perturb_adjacent(ratings, probability, rng)
            counts = build_threshold_counts(changed)
            accept, _ = smaa_acceptability(counts, draws, rng, chunk_size=draws)
            correlations.append(float(spearmanr(baseline_acceptability, accept).statistic))
            robust = set(np.flatnonzero(accept >= 0.90))
            union = baseline_robust | robust
            robust_jaccards.append(len(baseline_robust & robust) / len(union) if union else 1.0)
            baseline_classes = np.array([classify_acceptability(v) for v in baseline_acceptability])
            changed_classes = np.array([classify_acceptability(v) for v in accept])
            class_changes.append(float(np.mean(baseline_classes != changed_classes)))
        rows.append(
            {
                "adjacent_rating_error_probability": probability,
                "replicates": replicates,
                "weight_draws_per_replicate": draws,
                "mean_spearman_acceptability": np.mean(correlations),
                "sd_spearman_acceptability": np.std(correlations, ddof=1),
                "mean_robust_set_jaccard": np.mean(robust_jaccards),
                "mean_share_changing_classification": np.mean(class_changes),
            }
        )
    return pd.DataFrame(rows)


def relative_distance_gini(matrix: np.ndarray, chunk_size: int = 200) -> float:
    x = np.asarray(matrix, dtype=float)
    n, d = x.shape
    means = x.mean(axis=0)
    active = means > 0
    x = x[:, active]
    means = means[active]
    d = len(means)
    total = 0.0
    for start in range(0, n, chunk_size):
        block = x[start : start + chunk_size]
        normalized_diff = (block[:, None, :] - x[None, :, :]) / means[None, None, :]
        total += np.sqrt((normalized_diff * normalized_diff).sum(axis=2)).sum()
    return float(total / (2.0 * d * n * n))


def zonoid_support_points(counts: np.ndarray, directions: int, seed: int) -> pd.DataFrame:
    """Random-direction support points of the normalized 5D empirical lift zonoid."""
    x = counts.astype(float)
    n = len(x)
    means = x.mean(axis=0)
    generators = np.column_stack([np.full(n, 1.0 / n), x / (n * means)])
    rng = np.random.default_rng(seed)
    q = rng.normal(size=(directions, 5))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    q = np.vstack([q, -q, np.eye(5), -np.eye(5)])
    rows = []
    for direction in q:
        selected = generators @ direction > 0
        rows.append(generators[selected].sum(axis=0))
    points = np.unique(np.round(np.asarray(rows), 10), axis=0)
    return pd.DataFrame(points, columns=["population_share", "c2_share", "c3_share", "c4_share", "c5_share"])


def whole_database_summary(counts: np.ndarray, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    summary = pd.DataFrame(
        [
            {
                "n_incidents": len(counts),
                "dimensions": 4,
                "dimension_names": "c2,c3,c4,c5",
                "relative_distance_gini": relative_distance_gini(counts),
                "mean_c2": counts[:, 0].mean(),
                "mean_c3": counts[:, 1].mean(),
                "mean_c4": counts[:, 2].mean(),
                "mean_c5": counts[:, 3].mean(),
            }
        ]
    )
    support = zonoid_support_points(counts, directions=20_000, seed=seed)
    return summary, support


def fit_attention_model(attention_path: Path | None, incidents: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if attention_path is None:
        status = pd.DataFrame(
            [
                {
                    "status": "not run",
                    "reason": "No verified AIID incident report-count file was supplied.",
                    "required_columns": "incident_id, report_count",
                    "important_note": "MIT Number of occurrences is not a media-attention count.",
                }
            ]
        )
        return status, pd.DataFrame()

    if attention_path.suffix.lower() in {".xlsx", ".xls"}:
        attention = pd.read_excel(attention_path)
    else:
        attention = pd.read_csv(attention_path)
    required = {"incident_id", "report_count"}
    if not required.issubset(attention.columns):
        raise ValueError(f"Attention data must contain {sorted(required)}")
    attention = attention[["incident_id", "report_count"]].drop_duplicates("incident_id")
    model = incidents.merge(attention, on="incident_id", how="inner").copy()
    model["report_count"] = pd.to_numeric(model["report_count"], errors="coerce")
    model = model.loc[model["report_count"].notna() & (model["report_count"] >= 0)].copy()
    model["year_centered"] = pd.to_numeric(model["Year"], errors="coerce") - pd.to_numeric(model["Year"], errors="coerce").mean()
    domains = pd.get_dummies(model["Domain"].fillna("Unknown"), prefix="domain", drop_first=True, dtype=float)
    design = np.column_stack(
        [
            np.ones(len(model)),
            model[PROFILE_COLUMNS].to_numpy(float),
            model[["year_centered"]].fillna(0).to_numpy(float),
            domains.to_numpy(float),
        ]
    )
    names = ["intercept", *PROFILE_COLUMNS, "year_centered", *domains.columns.tolist()]
    y = model["report_count"].to_numpy(float)

    def objective(beta: np.ndarray) -> tuple[float, np.ndarray]:
        eta = np.clip(design @ beta, -20, 20)
        mu = np.exp(eta)
        penalty = 1e-6 * np.sum(beta[1:] ** 2)
        value = float(np.sum(mu - y * eta) + penalty)
        grad = design.T @ (mu - y)
        grad[1:] += 2e-6 * beta[1:]
        return value, grad

    start = np.zeros(design.shape[1])
    start[0] = np.log(max(y.mean(), 1e-6))
    bounds = [(None, None)] + [(0.0, None)] * 4 + [(None, None)] * (design.shape[1] - 5)
    result = minimize(
        lambda b: objective(b)[0],
        start,
        jac=lambda b: objective(b)[1],
        method="L-BFGS-B",
        bounds=bounds,
    )
    coefficients = pd.DataFrame({"term": names, "coefficient": result.x})
    threshold_beta = result.x[1:5]
    total = threshold_beta.sum()
    weights = threshold_beta / total if total > 0 else np.full(4, np.nan)
    utility = np.r_[0.0, np.cumsum(weights)]
    for k, weight in zip(THRESHOLDS, weights):
        coefficients.loc[coefficients["term"] == f"c{k}", "normalized_priority_weight"] = weight
    status = pd.DataFrame(
        [
            {
                "status": "complete" if result.success else "optimizer warning",
                "optimizer_message": result.message,
                "matched_incidents": len(model),
                "mean_report_count": y.mean(),
                "u1": utility[0],
                "u2": utility[1],
                "u3": utility[2],
                "u4": utility[3],
                "u5": utility[4],
            }
        ]
    )
    return status, coefficients


def save_figure(fig: plt.Figure, stem: Path) -> None:
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def style_axis(ax: plt.Axes) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def plot_dominance(summary: pd.DataFrame, path: Path) -> None:
    data = summary.loc[
        summary["relation"].isin(["strictly dominance-comparable (combined)", "incomparable", "same threshold profile"])
    ].copy()
    labels = ["Dominance-comparable", "Incomparable", "Same profile"]
    values = data.set_index("relation").loc[
        ["strictly dominance-comparable (combined)", "incomparable", "same threshold profile"],
        "share_of_all_unordered_pairs",
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bars = ax.barh(labels[::-1], values.to_numpy()[::-1], color=[COLORS["muted"], COLORS["orange"], COLORS["blue"]][::-1])
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of all unordered incident pairs")
    for bar, value in zip(bars, values.to_numpy()[::-1]):
        ax.text(value + 0.012, bar.get_y() + bar.get_height() / 2, f"{value:.1%}", va="center")
    style_axis(ax)
    fig.tight_layout()
    save_figure(fig, path)


def plot_top_overlap(overlap: pd.DataFrame, path: Path) -> None:
    methods = sorted(set(overlap["method_a"]) | set(overlap["method_b"]))
    matrix = np.eye(len(methods))
    index = {m: i for i, m in enumerate(methods)}
    for row in overlap.itertuples(index=False):
        i, j = index[row.method_a], index[row.method_b]
        matrix[i, j] = matrix[j, i] = row.jaccard
    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    image = ax.imshow(matrix, vmin=0, vmax=1, cmap="Blues")
    for i in range(len(methods)):
        for j in range(len(methods)):
            ax.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center", color="white" if matrix[i, j] > 0.55 else COLORS["ink"])
    ax.set_xticks(range(len(methods)), methods, rotation=28, ha="right")
    ax.set_yticks(range(len(methods)), methods)
    ax.set_title("Top-decile overlap across baseline rankings")
    fig.colorbar(image, ax=ax, label="Jaccard overlap", fraction=0.046)
    fig.tight_layout()
    save_figure(fig, path)


def plot_smaa(smaa: pd.DataFrame, path: Path) -> None:
    top = smaa.head(30).sort_values("top_10pct_acceptability")
    labels = [f"Incident {int(i)}" for i in top["incident_id"]]
    colors = [COLORS["blue"] if v >= 0.9 else COLORS["orange"] for v in top["top_10pct_acceptability"]]
    fig, ax = plt.subplots(figsize=(8.2, 8.0))
    ax.barh(labels, top["top_10pct_acceptability"], color=colors)
    ax.axvline(0.9, color=COLORS["red"], linestyle="--", linewidth=1.2, label="Robust threshold (0.90)")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Probability of entering the top 10%")
    ax.legend(frameon=False, loc="lower right")
    style_axis(ax)
    fig.tight_layout()
    save_figure(fig, path)


def plot_priority_shares(profile_pairs: pd.DataFrame, path: Path) -> None:
    data = profile_pairs.loc[profile_pairs["relation"] == "incomparable"]
    weights = data["incident_pair_count"].to_numpy(float)
    shares = data["priority_share_favoring_a"].to_numpy(float)
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ax.hist(shares, bins=np.linspace(0, 1, 21), weights=weights, color=COLORS["green"], edgecolor="white")
    ax.axvline(0.5, color=COLORS["ink"], linestyle="--", linewidth=1.2)
    ax.set_xlabel("Share of monotone priorities favoring profile A")
    ax.set_ylabel("Number of represented incident pairs")
    style_axis(ax)
    fig.tight_layout()
    save_figure(fig, path)


def lorenz_bounds(values: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(values, dtype=float)
    n = len(x)
    population = np.arange(n + 1) / n
    total = x.sum()
    if total <= 0:
        return population, np.zeros(n + 1), np.zeros(n + 1)
    lower = np.r_[0.0, np.cumsum(np.sort(x)) / total]
    upper = np.r_[0.0, np.cumsum(np.sort(x)[::-1]) / total]
    return population, lower, upper


def plot_threshold_zonoids(counts: np.ndarray, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(8.4, 7.4), sharex=True, sharey=True)
    for ax, col, k in zip(axes.flat, counts.T, THRESHOLDS):
        p, lower, upper = lorenz_bounds(col)
        ax.fill_between(p, lower, upper, color=COLORS["blue"], alpha=0.22)
        ax.plot(p, lower, color=COLORS["blue"], linewidth=1.8)
        ax.plot(p, upper, color=COLORS["blue"], linewidth=1.8)
        ax.plot([0, 1], [0, 1], color=COLORS["muted"], linestyle="--", linewidth=1)
        ax.set_title(f"Threshold c{k}: harms rated at least {k}")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.grid(color=COLORS["grid"], linewidth=0.7)
    fig.supxlabel("Population share of incidents")
    fig.supylabel("Share of threshold-count total")
    fig.tight_layout()
    save_figure(fig, path)


def plot_full_zonoid_pca(support: pd.DataFrame, path: Path) -> pd.DataFrame:
    pca = PCA(n_components=2)
    coordinates = pca.fit_transform(support.to_numpy(float))
    projected = support.copy()
    projected["pc1"] = coordinates[:, 0]
    projected["pc2"] = coordinates[:, 1]
    fig, ax = plt.subplots(figsize=(7.0, 5.2))
    ax.scatter(coordinates[:, 0], coordinates[:, 1], s=12, alpha=0.55, color=COLORS["blue"], edgecolors="none")
    ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.1%} of support-point variation)")
    ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.1%})")
    ax.set_title("Projection of sampled support points of the 5D lift zonoid")
    ax.grid(color=COLORS["grid"], linewidth=0.7)
    fig.tight_layout()
    save_figure(fig, path)
    return projected


def write_excel(path: Path, tables: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet[:31], index=False)
            ws = writer.book[sheet[:31]]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for column in ws.columns:
                values = [str(cell.value) if cell.value is not None else "" for cell in column[:200]]
                width = min(max(max(map(len, values), default=0) + 2, 11), 42)
                ws.column_dimensions[column[0].column_letter].width = width


def validate_core_math() -> None:
    a = np.array([1, 1, 1, 1])
    b = np.array([3, 3, 3, 0])
    expected = 1.0 / 27.0
    actual = priority_share_a(a - b)
    if not np.isclose(actual, expected, atol=1e-10):
        raise AssertionError(f"Simplex-volume test failed: expected {expected}, got {actual}")
    root, _ = one_parameter_break_even(a - b)
    if root is None or not np.isclose(root, 3.0):
        raise AssertionError(f"One-parameter break-even test failed: expected 3, got {root}")


def main() -> None:
    args = parse_args()
    validate_core_math()
    output = args.output.resolve()
    plots = output / "plots"
    output.mkdir(parents=True, exist_ok=True)
    plots.mkdir(parents=True, exist_ok=True)

    metadata, ratings, audit, excluded = load_and_prepare(args.input.resolve())
    incidents = make_incident_table(metadata, ratings)
    profiles, profile_pairs, dominance_summary = profile_and_dominance_analysis(incidents)
    rankings, top_overlap, baseline_corr = baseline_analysis(incidents)
    smaa = run_smaa(incidents, args.draws, args.seed)
    accept_by_id = smaa.set_index("incident_id")["top_10pct_acceptability"]
    baseline_accept = incidents["incident_id"].map(accept_by_id).to_numpy(float)
    noise = noise_sensitivity(
        ratings,
        baseline_accept,
        replicates=args.noise_replicates,
        draws=args.noise_draws,
        seed=args.seed,
    )
    counts = incidents[PROFILE_COLUMNS].to_numpy(int)
    zonoid_summary, support = whole_database_summary(counts, args.seed)
    projected_support = plot_full_zonoid_pca(support, plots / "whole_database_lift_zonoid_pca")
    attention_status, attention_coefficients = fit_attention_model(args.attention, incidents)

    tables = {
        "data_audit": audit,
        "excluded_incidents": excluded,
        "incident_profiles": incidents,
        "unique_profiles": profiles,
        "dominance_summary": dominance_summary,
        "profile_pair_tipping": profile_pairs,
        "baseline_rankings": rankings,
        "top10_overlap": top_overlap,
        "baseline_correlations": baseline_corr,
        "smaa_top10_acceptability": smaa,
        "noise_sensitivity": noise,
        "zonoid_summary": zonoid_summary,
        "zonoid_support_points": support,
        "zonoid_support_pca": projected_support,
        "attention_status": attention_status,
        "attention_coefficients": attention_coefficients,
    }
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False)
    write_excel(output / "mit_compound_harm_criticality.xlsx", tables)

    plot_dominance(dominance_summary, plots / "dominance_comparability")
    plot_top_overlap(top_overlap, plots / "baseline_top10_overlap")
    plot_smaa(smaa, plots / "smaa_top10_acceptability")
    plot_priority_shares(profile_pairs, plots / "incomparable_pair_priority_shares")
    plot_threshold_zonoids(counts, plots / "threshold_count_lorenz_zonoid_marginals")

    summary = {
        "input_file": args.input.name,
        "raw_file_copied_to_results": False,
        "complete_case_incidents": len(incidents),
        "unique_threshold_profiles": len(profiles),
        "smaa_weight_draws": args.draws,
        "top_decile_nominal_size": math.ceil(0.10 * len(incidents)),
        "attention_model_status": attention_status.iloc[0]["status"],
        "method_note": (
            "The validated severity_level_2pow5 analysis is unchanged. This separate analysis "
            "uses incidents as observations and c2..c5 as ordinal threshold summaries."
        ),
    }
    (output / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
