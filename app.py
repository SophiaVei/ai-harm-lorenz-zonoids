#!/usr/bin/env python3

from pathlib import Path

import pandas as pd
import plotly.graph_objs as go
from plotly.subplots import make_subplots
import streamlit as st


PAGE_TITLE = "MIT AI Incident Tracker: Ordinal AIH Pre-analysis"
RESULTS_DIR = Path(__file__).parent / "MIT" / "results"
ZONOID_2POW5_DIR = Path(__file__).parent / "MIT" / "severity_level_2pow5" / "results"
BY_CATEGORY_DIR = ZONOID_2POW5_DIR / "by_harm_category"
PATHWAY_PAIRS = [("Direct", "Indirect"), ("Direct", "Inferred"), ("Indirect", "Inferred")]
PAIR_COLORS = {
    "Direct vs Indirect": "#1f77b4",
    "Direct vs Inferred": "#2ca02c",
    "Indirect vs Inferred": "#d62728",
}
PAIR_FILLS = {
    "Direct vs Indirect": "rgba(31,119,180,0.18)",
    "Direct vs Inferred": "rgba(44,160,44,0.18)",
    "Indirect vs Inferred": "rgba(214,39,40,0.18)",
}
UNIVARIATE_PANELS = [
    ("Direct vs Indirect", "Direct"),
    ("Direct vs Indirect", "Indirect"),
    ("Direct vs Inferred", "Direct"),
    ("Direct vs Inferred", "Inferred"),
    ("Indirect vs Inferred", "Indirect"),
    ("Indirect vs Inferred", "Inferred"),
]


st.set_page_config(page_title=PAGE_TITLE, layout="wide")
st.markdown(
    """
    <style>
    :root {
        --mit-ink: #172033;
        --mit-muted: #667085;
        --mit-blue: #1f77b4;
        --mit-green: #2ca02c;
        --mit-red: #d62728;
        --mit-gold: #c58a1d;
        --mit-panel: #ffffff;
        --mit-border: #d9e2ec;
    }
    .stApp {
        background: linear-gradient(180deg, #f6f8fb 0%, #ffffff 300px);
        color: var(--mit-ink);
    }
    h1, h2, h3 {
        color: var(--mit-ink);
        letter-spacing: 0;
    }
    div[data-testid="stMarkdownContainer"] p {
        color: var(--mit-muted);
    }
    div[data-testid="stTabs"] button {
        font-weight: 700;
        color: #475467;
        border-radius: 0;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: var(--mit-blue);
        border-bottom-color: var(--mit-blue);
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid var(--mit-border);
        border-radius: 8px;
        overflow: hidden;
        background: var(--mit-panel);
    }
    div[data-testid="stExpander"] {
        border-color: var(--mit-border);
        border-radius: 8px;
        background: rgba(255,255,255,0.76);
    }
    .mit-header {
        border: 1px solid var(--mit-border);
        border-radius: 8px;
        padding: 18px 22px;
        margin: 4px 0 18px 0;
        background: linear-gradient(135deg, rgba(31,119,180,0.10), rgba(44,160,44,0.08) 52%, rgba(197,138,29,0.10));
    }
    .mit-header h1 {
        margin: 0 0 6px 0;
        font-size: 2.05rem;
        line-height: 1.2;
    }
    .mit-header p {
        margin: 0;
        color: #475467;
        font-size: 1rem;
    }
    .mit-callout {
        border-left: 4px solid var(--mit-blue);
        background: #f8fbff;
        padding: 10px 14px;
        border-radius: 6px;
        margin: 8px 0 14px 0;
        color: #344054;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="mit-header">
      <h1>MIT AI Incident Tracker Analysis</h1>
      <p>Ordinal AIH pre-analysis and severity-level pairwise zonoid views by harm category.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_mit_results(results_dir: Path):
    freq = pd.read_csv(results_dir / "mit_harm_category_rating_frequencies.csv")
    metrics = pd.read_csv(results_dir / "mit_aih_by_harm_category.csv")
    curves = pd.read_csv(results_dir / "mit_aih_curve_points.csv")
    summary = pd.read_csv(results_dir / "mit_analysis_summary.csv")
    return freq, metrics, curves, summary


@st.cache_data
def load_2pow5_by_category(by_category_dir: Path):
    points = pd.read_csv(by_category_dir / "mit_pairwise_zonoid_2pow5_by_harm_category_points.csv")
    univariate = pd.read_csv(by_category_dir / "mit_pairwise_zonoid_2pow5_by_harm_category_univariate_points.csv")
    summary = pd.read_csv(by_category_dir / "mit_pairwise_zonoid_2pow5_by_harm_category_summary.csv")
    frequency = pd.read_csv(ZONOID_2POW5_DIR / "mit_severity_level_frequency_by_harm_category.csv")
    return points, univariate, summary, frequency


def convex_hull_2d(coords):
    pts = sorted(set((round(float(x), 12), round(float(y), 12)) for x, y in coords))
    if len(pts) <= 1:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def plot_mit_lorenz(curves: pd.DataFrame, aih: pd.Series) -> go.Figure:
    fig = go.Figure()

    for harm_category, group in curves.groupby("harm_category"):
        group = group.sort_values("rating")
        x_vals = [0] + group["F_k"].tolist()
        y_vals = [0] + group["normalized_rank"].tolist()
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="lines+markers",
                name=f"{harm_category} ({aih[harm_category]:.3f})",
                line=dict(width=3),
                hovertemplate=(
                    "Cumulative share=%{x:.3f}<br>"
                    "Normalized rating rank=%{y:.3f}<extra></extra>"
                ),
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            line=dict(dash="dash", color="black"),
            name="Equality Line",
        )
    )

    fig.update_layout(
        xaxis=dict(
            title=dict(text="Cumulative Share of MIT Incident Ratings", font=dict(size=24, weight="bold")),
            tickfont=dict(size=20, color="#666666"),
            showgrid=True,
            gridcolor="#DDDDDD",
            zeroline=False,
            range=[0, 1.02],
        ),
        yaxis=dict(
            title=dict(text="Normalized Severity Rating Rank", font=dict(size=24, weight="bold")),
            tickfont=dict(size=20, color="#666666"),
            showgrid=True,
            gridcolor="#DDDDDD",
            zeroline=False,
            range=[0, 1.02],
        ),
        autosize=False,
        width=1120,
        height=660,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(255,255,255,1)",
        legend=dict(
            title=dict(text="MIT Harm Categories", font=dict(size=20, color="#333333")),
            font=dict(size=18),
            x=1.02,
            y=0.5,
            xanchor="left",
            yanchor="middle",
        ),
        margin=dict(l=60, r=330, t=60, b=60),
    )
    return fig


def plot_2pow5_zonoids(univariate: pd.DataFrame, harm_category: str) -> go.Figure:
    fig = make_subplots(
        rows=3,
        cols=2,
        subplot_titles=[f"{pair}: {pathway} frequency share" for pair, pathway in UNIVARIATE_PANELS],
        horizontal_spacing=0.10,
        vertical_spacing=0.13,
    )
    harm_points = univariate[univariate["analysis_scope"] == harm_category].copy()

    for idx, (pair_name, pathway) in enumerate(UNIVARIATE_PANELS):
        row = idx // 2 + 1
        col = idx % 2 + 1
        group = harm_points[
            (harm_points["pathway_pair"] == pair_name)
            & (harm_points["view_pathway"] == pathway)
        ].copy()
        coords = group[["population_share", "frequency_share"]].fillna(0).to_numpy()
        hull = convex_hull_2d(coords)
        color = PAIR_COLORS[pair_name]

        if hull:
            hx = [p[0] for p in hull] + [hull[0][0]]
            hy = [p[1] for p in hull] + [hull[0][1]]
            fig.add_trace(
                go.Scatter(
                    x=hx,
                    y=hy,
                    mode="lines",
                    fill="toself",
                    fillcolor=PAIR_FILLS[pair_name],
                    line=dict(color="#172033", width=2.5),
                    name="2^5 boundary",
                    legendgroup="boundary",
                    showlegend=idx == 0,
                    hovertemplate="Population share=%{x:.3f}<br>Frequency share=%{y:.3f}<extra></extra>",
                ),
                row=row,
                col=col,
            )

        fig.add_trace(
            go.Scatter(
                x=group["population_share"],
                y=group["frequency_share"],
                mode="markers",
                marker=dict(
                    size=9,
                    color=group["Size"],
                    colorscale="Viridis",
                    cmin=0,
                    cmax=5,
                    showscale=idx == 1,
                    colorbar=dict(title="Subset size", len=0.76, y=0.5) if idx == 1 else None,
                    opacity=0.86,
                    line=dict(color="#172033", width=0.45),
                ),
                text=group["Severity levels"],
                customdata=group[["Size", "Groups", "frequency_sum", "total_frequency"]],
                name="subset point",
                legendgroup="points",
                showlegend=idx == 0,
                hovertemplate=(
                    "Subset=%{text}<br>"
                    "Subset size=%{customdata[0]}<br>"
                    "Population share=%{x:.3f}<br>"
                    "Frequency share=%{y:.3f}<br>"
                    "Frequency sum=%{customdata[2]} / %{customdata[3]}<extra></extra>"
                ),
            ),
            row=row,
            col=col,
        )

        singletons = group[group["Size"] == 1]
        fig.add_trace(
            go.Scatter(
                x=singletons["population_share"],
                y=singletons["frequency_share"],
                mode="text",
                text=["s" + str(v).strip("{}").replace(",", "") for v in singletons["Severity levels"]],
                textposition="top right",
                textfont=dict(size=10, color="#172033"),
                showlegend=False,
                hoverinfo="skip",
            ),
            row=row,
            col=col,
        )

        fig.update_xaxes(title_text="Population share of severity levels", range=[-0.03, 1.03], row=row, col=col)
        fig.update_yaxes(title_text=f"{pathway} frequency share", range=[-0.10, 1.10], row=row, col=col)

    fig.update_layout(
        title=f"Pairwise Lorenz zonoids: univariate 2^5 boundary views - {harm_category}",
        height=1180,
        legend=dict(orientation="h", yanchor="bottom", y=-0.06, xanchor="center", x=0.5),
        plot_bgcolor="white",
        margin=dict(l=40, r=90, t=95, b=90),
    )
    return fig


def format_2pow5_subset_table(points: pd.DataFrame, harm_category: str, selected_pair: str) -> pd.DataFrame:
    first, second = selected_pair.split(" vs ")
    columns = [
        "Size",
        "Severity levels",
        "Groups",
        "Point of the Lorenz zonoid",
        "population_share",
        f"{first}_share",
        f"{second}_share",
        f"{first}_sum",
        f"{first}_total",
        f"{second}_sum",
        f"{second}_total",
    ]
    subset = points[
        (points["analysis_scope"] == harm_category)
        & (points["pathway_pair"] == selected_pair)
    ].copy()
    subset = subset[columns].reset_index(drop=True)
    subset.insert(0, "Subset row", range(1, len(subset) + 1))
    return subset.rename(
        columns={
            "Severity levels": "Subset of severity levels",
            "Point of the Lorenz zonoid": "Zonoid point",
            "population_share": "Subset size / 5",
            f"{first}_share": f"{first} frequency share",
            f"{second}_share": f"{second} frequency share",
            f"{first}_sum": f"{first} frequency sum",
            f"{first}_total": f"{first} total frequency",
            f"{second}_sum": f"{second} frequency sum",
            f"{second}_total": f"{second} total frequency",
        }
    )


def format_univariate_panel_table(univariate: pd.DataFrame, harm_category: str, selected_panel: str) -> pd.DataFrame:
    pair_name, pathway = selected_panel.split(" | ")
    subset = univariate[
        (univariate["analysis_scope"] == harm_category)
        & (univariate["pathway_pair"] == pair_name)
        & (univariate["view_pathway"] == pathway)
    ].copy()
    subset = subset[
        [
            "Size",
            "Severity levels",
            "Groups",
            "population_share",
            "frequency_share",
            "frequency_sum",
            "total_frequency",
        ]
    ].reset_index(drop=True)
    subset.insert(0, "Subset row", range(1, len(subset) + 1))
    return subset.rename(
        columns={
            "Severity levels": "Subset of severity levels",
            "population_share": "Population share (subset size / 5)",
            "frequency_share": f"{pathway} frequency share",
            "frequency_sum": f"{pathway} frequency sum",
            "total_frequency": f"{pathway} total frequency",
        }
    )

freq_df, metrics_df, curves_df, summary_df = load_mit_results(RESULTS_DIR)
tab_aih, tab_zonoid = st.tabs(["AIH pre-analysis", "Pairwise Zonoids by harm category"])

with tab_aih:
    with st.expander("Analysis summary", expanded=True):
        st.dataframe(summary_df, use_container_width=True)

    pathway = st.selectbox("Select MIT severity pathway:", sorted(freq_df["pathway"].unique()))

    freq_pathway = freq_df[freq_df["pathway"] == pathway].copy()
    metrics_pathway = metrics_df[metrics_df["pathway"] == pathway].copy()
    curves_pathway = curves_df[curves_df["pathway"] == pathway].copy()

    metrics_pathway = metrics_pathway.sort_values("AIH", ascending=False)
    aih_series = metrics_pathway.set_index("harm_category")["AIH"]

    st.markdown("### AIH by MIT Harm Category")
    st.dataframe(aih_series.rename("AIH"), use_container_width=True)

    st.markdown(f"### Lorenz Curves (AIH): Normalized Severity Rating Rank - {pathway}")
    st.plotly_chart(plot_mit_lorenz(curves_pathway, aih_series), use_container_width=True, key=f"mit_lorenz_{pathway}")

    with st.expander("Aggregated rating-frequency table used for AIH"):
        st.dataframe(freq_pathway, use_container_width=True)

    with st.expander("Inspect ordered rating shares used for the AIH curve"):
        selected_category = st.selectbox("Select MIT harm category to inspect:", metrics_pathway["harm_category"])
        debug_df = curves_pathway[curves_pathway["harm_category"] == selected_category].sort_values("rating")
        st.dataframe(debug_df[["rating", "freq", "p_k", "F_k", "normalized_rank"]], use_container_width=True)

with tab_zonoid:
    zonoid_points, zonoid_univariate, zonoid_summary, severity_frequency = load_2pow5_by_category(BY_CATEGORY_DIR)
    harm_categories = sorted(zonoid_points["analysis_scope"].unique())
    selected_harm = st.selectbox("Select MIT harm category:", harm_categories, key="zonoid_harm_category")

    st.caption(
        "Each black dot is one subset of the five severity levels. The visible plot is the 2D projection; "
        "hover over a dot to see the exact subset and zonoid point."
    )
    st.plotly_chart(plot_2pow5_zonoids(zonoid_univariate, selected_harm), use_container_width=True, key=f"zonoid_2pow5_{selected_harm}")

    st.markdown("### Severity-level frequency table")
    st.dataframe(
        severity_frequency[severity_frequency["harm_category"] == selected_harm].reset_index(drop=True),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### 2^5 calculation summary")
    st.dataframe(
        zonoid_summary[zonoid_summary["Analysis scope"] == selected_harm].reset_index(drop=True),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Univariate dataset used in a selected panel")
    st.caption("This table has 32 rows for one of the six panels: one empty subset plus the 31 non-empty subsets of {1,2,3,4,5}.")
    selected_panel = st.selectbox(
        "Select panel dataset:",
        [f"{pair} | {pathway}" for pair, pathway in UNIVARIATE_PANELS],
        key="zonoid_panel_data",
    )
    panel_data = format_univariate_panel_table(zonoid_univariate, selected_harm, selected_panel)
    st.dataframe(panel_data, use_container_width=True, hide_index=True)

    with st.expander("Optional: inspect full pairwise 3-coordinate subset table"):
        selected_pair = st.selectbox(
            "Select pathway pair data:",
            [f"{first} vs {second}" for first, second in PATHWAY_PAIRS],
            key="zonoid_pair_data",
        )
        subset_data = format_2pow5_subset_table(zonoid_points, selected_harm, selected_pair)
        st.dataframe(subset_data, use_container_width=True, hide_index=True)







