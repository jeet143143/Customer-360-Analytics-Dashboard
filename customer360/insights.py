"""Business insight generation for the Customer 360 dashboard."""

from __future__ import annotations

import pandas as pd


def calculate_kpis(segmented_rfm: pd.DataFrame, transactions: pd.DataFrame) -> dict[str, float]:
    """Calculate dashboard KPI values."""
    total_customers = int(segmented_rfm["CustomerID"].nunique()) if not segmented_rfm.empty else 0
    total_revenue = float(segmented_rfm["Monetary"].sum()) if not segmented_rfm.empty else 0.0
    avg_revenue = total_revenue / total_customers if total_customers else 0.0
    retention_rate = (
        float((segmented_rfm["Frequency"] > 1).mean()) if total_customers and "Frequency" in segmented_rfm else 0.0
    )

    observed_days = 1
    if not transactions.empty:
        observed_days = max((transactions["InvoiceDate"].max() - transactions["InvoiceDate"].min()).days, 1)
    annualized_revenue_per_customer = avg_revenue * (365 / observed_days)
    clv_approx = annualized_revenue_per_customer * 2.5

    return {
        "total_customers": total_customers,
        "total_revenue": total_revenue,
        "avg_revenue_per_customer": avg_revenue,
        "clv_approx": clv_approx,
        "retention_rate": retention_rate,
    }


def generate_business_insights(segmented_rfm: pd.DataFrame) -> list[str]:
    """Generate plain-language insights and recommended actions."""
    if segmented_rfm.empty:
        return ["No customers match the current filters."]

    segment_revenue = segmented_rfm.groupby("Segment", observed=False)["Monetary"].sum().sort_values(ascending=False)
    segment_counts = segmented_rfm.groupby("Segment", observed=False)["CustomerID"].nunique().sort_values(ascending=False)
    top_revenue_segment = str(segment_revenue.index[0])
    churn_risk = segmented_rfm[segmented_rfm["Segment"].isin(["At Risk", "Lost Customers"])]
    champions = segmented_rfm[segmented_rfm["Segment"] == "Champions"]
    top_customers = segmented_rfm.nlargest(min(5, len(segmented_rfm)), "Monetary")["CustomerID"].tolist()

    insights = [
        f"{top_revenue_segment} is the highest revenue-generating segment, contributing ${segment_revenue.iloc[0]:,.0f}.",
        f"{len(churn_risk):,} customers are in churn-risk segments; prioritize win-back and retention journeys.",
        f"Most valuable customers by spend: {', '.join(top_customers)}.",
    ]

    if not champions.empty:
        insights.append(
            f"Champions generate ${champions['Monetary'].sum():,.0f}; use loyalty perks and referral offers before discounting."
        )

    if "Lost Customers" in segment_counts.index and segment_counts.loc["Lost Customers"] > 0:
        insights.append(
            "Lost Customers should receive low-cost reactivation campaigns before high-margin discounts."
        )

    if "Potential Loyalists" in segment_counts.index and segment_counts.loc["Potential Loyalists"] > 0:
        insights.append(
            "Potential Loyalists are good candidates for bundles, replenishment reminders, and first-loyalty-tier offers."
        )

    return insights

