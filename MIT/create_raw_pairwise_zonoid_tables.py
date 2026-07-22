from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pandas as pd

RAW_CSV = Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv")
OUTPUT_XLSX = Path(r"C:\Users\sophi\MIT_zonoid\MIT\results\mit_raw_pairwise_zonoid_tables.xlsx")
SEVERITY_LEVELS = [1, 2, 3, 4, 5]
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


def load_raw() -> pd.DataFrame:
    usecols = [f"{harm}_Severity_{pathway}" for harm in HARM_DIMENSIONS for pathway in ["Direct", "Indirect", "Inferred"]]
    return pd.read_csv(RAW_CSV, usecols=usecols)


def severity_frequency_table(raw: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    rows = []
    for severity in SEVERITY_LEVELS:
        row = {"severity_level": severity}
        for pathway in pair:
            cols = [f"{harm}_Severity_{pathway}" for harm in HARM_DIMENSIONS]
            values = raw[cols].apply(pd.to_numeric, errors="coerce")
            row[f"{pathway.lower()}_freq"] = int((values == severity).sum().sum())
        rows.append(row)
    return pd.DataFrame(rows)


def table1_style_points(freq: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    x_col = f"{pair[0].lower()}_freq"
    y_col = f"{pair[1].lower()}_freq"
    x_total = freq[x_col].sum()
    y_total = freq[y_col].sum()
    n = len(freq)

    rows = []
    for subset_size in range(n + 1):
        for subset in combinations(SEVERITY_LEVELS, subset_size):
            selected = freq[freq["severity_level"].isin(subset)]
            x_sum = int(selected[x_col].sum())
            y_sum = int(selected[y_col].sum())
            rows.append(
                {
                    "Size": subset_size,
                    "Groups": "{" + ", ".join(str(s) for s in subset) + "}",
                    "Population share k/n": subset_size / n,
                    f"Sum {pair[0]} frequencies": x_sum,
                    f"Total {pair[0]} frequencies": int(x_total),
                    f"{pair[0]} share": x_sum / x_total if x_total else 0,
                    f"Sum {pair[1]} frequencies": y_sum,
                    f"Total {pair[1]} frequencies": int(y_total),
                    f"{pair[1]} share": y_sum / y_total if y_total else 0,
                    "Point of Lorenz zonoid": (
                        f"({subset_size}/{n}, "
                        f"{x_sum}/{int(x_total)}, "
                        f"{y_sum}/{int(y_total)})"
                    ),
                    "Point decimal": (
                        f"({subset_size / n:.6f}, "
                        f"{(x_sum / x_total if x_total else 0):.6f}, "
                        f"{(y_sum / y_total if y_total else 0):.6f})"
                    ),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    OUTPUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    raw = load_raw()

    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        summary_rows = []
        for pair in PATHWAY_PAIRS:
            freq = severity_frequency_table(raw, pair)
            points = table1_style_points(freq, pair)
            sheet_name = f"{pair[0]}_{pair[1]}"[:31]
            points.to_excel(writer, sheet_name=sheet_name, index=False)
            freq.to_excel(writer, sheet_name=f"freq_{sheet_name}"[:31], index=False)
            summary_rows.append(
                {
                    "Pathway pair": f"{pair[0]} vs {pair[1]}",
                    "n severity levels": len(SEVERITY_LEVELS),
                    "zonoid table rows": len(points),
                    "severity levels used": "1, 2, 3, 4, 5",
                }
            )
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="summary", index=False)

    print(OUTPUT_XLSX)


if __name__ == "__main__":
    main()