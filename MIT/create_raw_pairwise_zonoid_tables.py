from __future__ import annotations

from pathlib import Path

import pandas as pd

RAW_CSV = Path(r"C:\Users\sophi\AIH-1\MIT\AI_Incident_Tracker_Export_10-Jun-2026.csv")
OUTPUT_XLSX = Path(r"C:\Users\sophi\MIT_zonoid\MIT\results\mit_raw_pairwise_zonoid_tables.xlsx")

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
    usecols = [
        f"{harm}_Severity_{pathway}"
        for harm in HARM_DIMENSIONS
        for pathway in ["Direct", "Indirect", "Inferred"]
    ]
    return pd.read_csv(RAW_CSV, usecols=usecols)


def build_raw_pair_observations(raw: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    """Return one raw bivariate observation per incident-harm cell for a pathway pair."""
    first, second = pair
    frames = []
    for harm in HARM_DIMENSIONS:
        x_col = f"{harm}_Severity_{first}"
        y_col = f"{harm}_Severity_{second}"
        frame = pd.DataFrame(
            {
                "harm_category": harm.replace("_", " "),
                first: pd.to_numeric(raw[x_col], errors="coerce").fillna(0).astype(int),
                second: pd.to_numeric(raw[y_col], errors="coerce").fillna(0).astype(int),
            }
        )
        frames.append(frame)

    observations = pd.concat(frames, ignore_index=True)
    return observations[(observations[first] > 0) | (observations[second] > 0)].copy()


def raw_pair_frequency_table(observations: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    first, second = pair
    return (
        observations.groupby([first, second], dropna=False)
        .size()
        .reset_index(name="Raw frequency")
        .sort_values([first, second])
        .reset_index(drop=True)
    )


def format_fraction(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "0/0"
    if numerator == denominator:
        return "1"
    if numerator == 0:
        return "0"
    return f"{numerator}/{denominator}"


def compact_table1_style(freq: pd.DataFrame, pair: tuple[str, str]) -> pd.DataFrame:
    """Create a Table-1-style compact table using the raw observed pathway pairs.

    Table 1 in the methodology paper enumerates subsets of bivariate observations.
    The MIT raw file has many repeated bivariate observations, so identical pairs are
    collapsed into frequency-weighted groups. Each row is therefore an actual raw pair
    such as {(1,1)}, with its frequency and its Lorenz-zonoid contribution.
    """
    first, second = pair
    n = int(freq["Raw frequency"].sum())
    first_total = int((freq[first] * freq["Raw frequency"]).sum())
    second_total = int((freq[second] * freq["Raw frequency"]).sum())

    rows = []
    for _, row in freq.iterrows():
        x = int(row[first])
        y = int(row[second])
        raw_frequency = int(row["Raw frequency"])
        first_sum = raw_frequency * x
        second_sum = raw_frequency * y
        rows.append(
            {
                "Size": raw_frequency,
                "Groups": f"{{({x},{y})}}",
                "Point of the Lorenz zonoid": (
                    f"({format_fraction(raw_frequency, n)}, "
                    f"{format_fraction(first_sum, first_total)}, "
                    f"{format_fraction(second_sum, second_total)})"
                ),
                "Point decimal": (
                    f"({raw_frequency / n:.6f}, "
                    f"{(first_sum / first_total if first_total else 0):.6f}, "
                    f"{(second_sum / second_total if second_total else 0):.6f})"
                ),
                "Raw frequency": raw_frequency,
                f"{first} severity sum": first_sum,
                f"Total {first} severity": first_total,
                f"{second} severity sum": second_sum,
                f"Total {second} severity": second_total,
            }
        )

    rows.append(
        {
            "Size": n,
            "Groups": "All observed pairs",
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


def main() -> None:
    OUTPUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    raw = load_raw()

    summary_rows = []
    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        for pair in PATHWAY_PAIRS:
            observations = build_raw_pair_observations(raw, pair)
            freq = raw_pair_frequency_table(observations, pair)
            table = compact_table1_style(freq, pair)
            sheet_name = f"{pair[0]}_{pair[1]}"[:31]
            table.to_excel(writer, sheet_name=sheet_name, index=False)
            freq.to_excel(writer, sheet_name=f"freq_{sheet_name}"[:31], index=False)

            unique_pairs = len(freq)
            raw_n = len(observations)
            summary_rows.append(
                {
                    "Pathway pair": f"{pair[0]} vs {pair[1]}",
                    "Raw bivariate observations": raw_n,
                    "Distinct observed pairs": unique_pairs,
                    "Compact table rows": len(table),
                    "Exact subsets over distinct pairs": f"2^{unique_pairs} - 1",
                    "Exact subsets over raw observations": f"2^{raw_n} - 1",
                    "Note": (
                        "The table collapses identical raw pathway pairs into frequency-weighted "
                        "groups, because the full subset enumeration is not practical in Excel."
                    ),
                }
            )

        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="summary", index=False)

    print(OUTPUT_XLSX)


if __name__ == "__main__":
    main()
