"""Interactive Customer 360 Analytics and Segmentation Dashboard."""

from __future__ import annotations

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from customer360.data_cleaning import clean_transactions, load_transactions
from customer360.insights import calculate_kpis, generate_business_insights
from customer360.rfm_calculation import calculate_rfm, score_rfm
from customer360.segmentation import SEGMENT_ORDER, add_kmeans_clusters, assign_segments, build_segment_summary


DATA_PATH = Path("data/sample_transactions.csv")


st.set_page_config(
    page_title="Customer 360 Analytics",
    page_icon="360",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    :root {
        --surface: #ffffff;
        --ink: #17202a;
        --muted: #667085;
        --line: #d9dee7;
        --accent: #136f63;
        --accent-soft: #e7f4f1;
    }
    .stApp {
        background: #f7f8fb;
        color: var(--ink);
    }
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1480px;
    }
    h1, h2, h3 {
        letter-spacing: 0;
    }
    div[data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 1rem 1rem 0.8rem;
        box-shadow: 0 6px 24px rgba(22, 34, 51, 0.05);
        transition: transform 140ms ease, box-shadow 140ms ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 30px rgba(22, 34, 51, 0.09);
    }
    div[data-testid="stMetricLabel"] {
        color: var(--muted);
    }
    section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid var(--line);
    }
    div[data-testid="stExpander"] {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_clean_data(path: str) -> pd.DataFrame:
    return clean_transactions(load_transactions(path))


def prepare_customer_view(transactions: pd.DataFrame) -> pd.DataFrame:
    rfm = calculate_rfm(transactions)
    scored = score_rfm(rfm)
    segmented = assign_segments(scored)
    return add_kmeans_clusters(segmented)


def money(value: float) -> str:
    return f"${value:,.0f}"


def percent(value: float) -> str:
    return f"{value:.1%}"


def segment_palette() -> alt.Scale:
    return alt.Scale(
        domain=SEGMENT_ORDER,
        range=["#136f63", "#4f7cac", "#d6a437", "#c75d2c", "#7f1d1d"],
    )


transactions = load_clean_data(str(DATA_PATH))

st.title("Customer 360 Analytics and Segmentation")
st.caption("RFM-powered customer intelligence for revenue growth, retention, and lifecycle targeting.")

with st.sidebar:
    st.header("Filters")
    min_date = transactions["InvoiceDate"].min().date()
    max_date = transactions["InvoiceDate"].max().date()
    date_range = st.date_input("Invoice date range", (min_date, max_date), min_value=min_date, max_value=max_date)
    countries = sorted(transactions["Country"].dropna().unique().tolist())
    selected_countries = st.multiselect("Region / country", countries, default=countries)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered_transactions = transactions[
    (transactions["InvoiceDate"].dt.date >= start_date)
    & (transactions["InvoiceDate"].dt.date <= end_date)
    & (transactions["Country"].isin(selected_countries))
].copy()

customer_view = prepare_customer_view(filtered_transactions)
available_segments = [segment for segment in SEGMENT_ORDER if segment in customer_view["Segment"].astype(str).unique()]

with st.sidebar:
    selected_segments = st.multiselect("Segment", available_segments, default=available_segments)
    cluster_toggle = st.checkbox("Show K-Means cluster comparison", value=True)

customer_view = customer_view[customer_view["Segment"].astype(str).isin(selected_segments)]
filtered_transactions = filtered_transactions[filtered_transactions["CustomerID"].isin(customer_view["CustomerID"])]
segment_summary = build_segment_summary(customer_view)
kpis = calculate_kpis(customer_view, filtered_transactions)

metric_cols = st.columns(4)
metric_cols[0].metric("Total Customers", f"{kpis['total_customers']:,}")
metric_cols[1].metric("Avg Revenue / Customer", money(kpis["avg_revenue_per_customer"]))
metric_cols[2].metric("Approx. CLV", money(kpis["clv_approx"]))
metric_cols[3].metric("Retention Rate", percent(kpis["retention_rate"]))

st.subheader("Executive Insights")
insight_cols = st.columns(3)
for index, insight in enumerate(generate_business_insights(customer_view)):
    insight_cols[index % 3].info(insight)

chart_left, chart_right = st.columns((1.15, 0.85))

with chart_left:
    st.subheader("Customers by Segment")
    bar = (
        alt.Chart(segment_summary)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
        .encode(
            x=alt.X("Customers:Q", title="Customers"),
            y=alt.Y("Segment:N", title=None, sort=SEGMENT_ORDER),
            color=alt.Color("Segment:N", scale=segment_palette(), legend=None),
            tooltip=[
                alt.Tooltip("Segment:N"),
                alt.Tooltip("Customers:Q", format=","),
                alt.Tooltip("Revenue:Q", format="$,.0f"),
                alt.Tooltip("AvgMonetary:Q", title="Avg monetary", format="$,.0f"),
            ],
        )
        .properties(height=330)
    )
    st.altair_chart(bar, width="stretch")

with chart_right:
    st.subheader("Revenue Contribution")
    pie = (
        alt.Chart(segment_summary)
        .mark_arc(innerRadius=68, outerRadius=132)
        .encode(
            theta=alt.Theta("Revenue:Q"),
            color=alt.Color("Segment:N", scale=segment_palette()),
            tooltip=[
                alt.Tooltip("Segment:N"),
                alt.Tooltip("Revenue:Q", format="$,.0f"),
                alt.Tooltip("RevenueShare:Q", title="Revenue share", format=".1%"),
            ],
        )
        .properties(height=330)
    )
    st.altair_chart(pie, width="stretch")

trend, heat = st.columns((1.2, 0.8))

with trend:
    st.subheader("Purchase Trends Over Time")
    if filtered_transactions.empty:
        st.warning("No purchase activity matches the current filters.")
    else:
        trend_data = (
            filtered_transactions.assign(Week=filtered_transactions["InvoiceDate"].dt.to_period("W").dt.start_time)
            .groupby("Week")
            .agg(Revenue=("TotalAmount", "sum"), Orders=("TransactionID", "nunique"), Customers=("CustomerID", "nunique"))
            .reset_index()
        )
        line = (
            alt.Chart(trend_data)
            .mark_line(point=True, interpolate="monotone", color="#136f63")
            .encode(
                x=alt.X("Week:T", title="Week"),
                y=alt.Y("Revenue:Q", title="Revenue"),
                tooltip=[
                    alt.Tooltip("Week:T", format="%b %d, %Y"),
                    alt.Tooltip("Revenue:Q", format="$,.0f"),
                    alt.Tooltip("Orders:Q", format=","),
                    alt.Tooltip("Customers:Q", format=","),
                ],
            )
            .properties(height=330)
        )
        st.altair_chart(line, width="stretch")

with heat:
    st.subheader("RFM Distribution")
    heatmap_data = (
        customer_view.groupby(["R_Score", "F_Score"], observed=False)
        .agg(Customers=("CustomerID", "nunique"), Revenue=("Monetary", "sum"))
        .reset_index()
    )
    heatmap = (
        alt.Chart(heatmap_data)
        .mark_rect()
        .encode(
            x=alt.X("F_Score:O", title="Frequency score"),
            y=alt.Y("R_Score:O", title="Recency score", sort="descending"),
            color=alt.Color("Customers:Q", scale=alt.Scale(scheme="tealblues")),
            tooltip=[
                alt.Tooltip("R_Score:O", title="Recency score"),
                alt.Tooltip("F_Score:O", title="Frequency score"),
                alt.Tooltip("Customers:Q", format=","),
                alt.Tooltip("Revenue:Q", format="$,.0f"),
            ],
        )
        .properties(height=330)
    )
    st.altair_chart(heatmap, width="stretch")

if cluster_toggle:
    st.subheader("K-Means Cluster Comparison")
    cluster_summary = (
        customer_view.groupby(["Cluster", "Segment"], observed=False)
        .agg(Customers=("CustomerID", "nunique"), Revenue=("Monetary", "sum"))
        .reset_index()
    )
    cluster_chart = (
        alt.Chart(cluster_summary)
        .mark_bar()
        .encode(
            x=alt.X("Cluster:N", title="Cluster"),
            y=alt.Y("Customers:Q", title="Customers"),
            color=alt.Color("Segment:N", scale=segment_palette()),
            tooltip=[
                alt.Tooltip("Cluster:N"),
                alt.Tooltip("Segment:N"),
                alt.Tooltip("Customers:Q", format=","),
                alt.Tooltip("Revenue:Q", format="$,.0f"),
            ],
        )
        .properties(height=260)
    )
    st.altair_chart(cluster_chart, width="stretch")

st.subheader("Customer Drill-Down")
drill_col, sort_col = st.columns((1, 1))
with drill_col:
    drill_segment = st.selectbox("Drill into segment", available_segments if available_segments else ["No data"])
with sort_col:
    sort_by = st.selectbox("Sort customers by", ["Monetary", "Recency", "Frequency", "RFM_Total"])

drill_data = customer_view[customer_view["Segment"].astype(str) == drill_segment].sort_values(
    sort_by, ascending=sort_by == "Recency"
)
st.dataframe(
    drill_data[
        [
            "CustomerID",
            "Country",
            "Segment",
            "Cluster",
            "RFM_Score",
            "Recency",
            "Frequency",
            "Monetary",
            "FirstPurchaseDate",
            "LastPurchaseDate",
        ]
    ],
    width="stretch",
    hide_index=True,
)

st.download_button(
    "Download segmented customers",
    customer_view.to_csv(index=False).encode("utf-8"),
    file_name="segmented_customers.csv",
    mime="text/csv",
)
