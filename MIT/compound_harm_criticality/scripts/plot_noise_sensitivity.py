"""Create the compact audit figure for adjacent-level noise sensitivity."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    results = root / "results"
    plots = results / "plots"
    plots.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(results / "noise_sensitivity.csv")

    x = 100 * data["adjacent_rating_error_probability"]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.plot(
        x,
        data["mean_spearman_acceptability"],
        marker="o",
        linewidth=2.3,
        label="Acceptability rank correlation",
        color="#2678B8",
    )
    ax.plot(
        x,
        data["mean_robust_set_jaccard"],
        marker="s",
        linewidth=2.3,
        label="Robust-set Jaccard",
        color="#F28E2B",
    )
    ax.set_xlabel("Ratings perturbed by one adjacent level (%)")
    ax.set_ylabel("Mean robustness measure")
    ax.set_xticks(x)
    ax.set_ylim(0, 1)
    ax.grid(axis="y", color="#D8DEE8", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    for suffix in ("pdf", "png"):
        fig.savefig(plots / f"noise_sensitivity.{suffix}", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
