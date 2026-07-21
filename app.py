#!/usr/bin/env python3

from pathlib import Path

import pandas as pd
import plotly.graph_objs as go
import streamlit as st


PAGE_TITLE = "MIT AI Incident Tracker: Ordinal AIH Pre-analysis"
RESULTS_DIR = Path(__file__).parent / "MIT" / "results"


st.set_page_config(page_title=PAGE_TITLE, layout="wide")
st.title(PAGE_TITLE)


@st.cache_data
def load_mit_results(results_dir: Path):
    freq = pd.read_csv(results_dir / "mit_harm_category_rating_frequencies.csv")
    metrics = pd.read_csv(results_dir / "mit_aih_by_harm_category.csv")
    curves = pd.read_csv(results_dir / "mit_aih_curve_points.csv")
    summary = pd.read_csv(results_dir / "mit_analysis_summary.csv")
    return freq, metrics, curves, summary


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


freq_df, metrics_df, curves_df, summary_df = load_mit_results(RESULTS_DIR)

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