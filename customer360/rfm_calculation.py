"""RFM metric and scoring logic."""

from __future__ import annotations

import pandas as pd


def _score_by_rank(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Score a numeric series from 1 to 5 using percentile ranks.

    Percentile ranks avoid the duplicate-bin failures that can happen with
    qcut on realistic datasets where many customers have the same frequency.
    """
    if series.nunique(dropna=True) <= 1:
        return pd.Series(3, index=series.index, dtype="int64")

    percentiles = series.rank(method="average", pct=True)
    if not higher_is_better:
        percentiles = 1 - percentiles + (1 / len(series))

    scores = pd.cut(
        percentiles,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=[1, 2, 3, 4, 5],
        include_lowest=True,
    )
    return scores.astype("int64")


def calculate_rfm(transactions: pd.DataFrame, as_of_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Calculate recency, frequency, and monetary metrics by customer."""
    if transactions.empty:
        return pd.DataFrame(
            columns=[
                "CustomerID",
                "FirstPurchaseDate",
                "LastPurchaseDate",
                "Recency",
                "Frequency",
                "Monetary",
                "Country",
            ]
        )

    as_of = as_of_date or (transactions["InvoiceDate"].max() + pd.Timedelta(days=1))

    country_mode = (
        transactions.groupby("CustomerID")["Country"]
        .agg(lambda values: values.mode().iat[0] if not values.mode().empty else "Unknown")
        .rename("Country")
    )

    rfm = transactions.groupby("CustomerID").agg(
        FirstPurchaseDate=("InvoiceDate", "min"),
        LastPurchaseDate=("InvoiceDate", "max"),
        Recency=("InvoiceDate", lambda dates: (as_of - dates.max()).days),
        Frequency=("TransactionID", "nunique"),
        Monetary=("TotalAmount", "sum"),
    )
    rfm = rfm.join(country_mode).reset_index()
    rfm["Monetary"] = rfm["Monetary"].round(2)
    return rfm


def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    """Assign 1-5 RFM scores and a combined RFM score."""
    scored = rfm.copy()
    if scored.empty:
        for column in ["R_Score", "F_Score", "M_Score", "RFM_Score"]:
            scored[column] = pd.Series(dtype="object")
        return scored

    scored["R_Score"] = _score_by_rank(scored["Recency"], higher_is_better=False)
    scored["F_Score"] = _score_by_rank(scored["Frequency"], higher_is_better=True)
    scored["M_Score"] = _score_by_rank(scored["Monetary"], higher_is_better=True)
    scored["RFM_Score"] = (
        scored["R_Score"].astype(str) + scored["F_Score"].astype(str) + scored["M_Score"].astype(str)
    )
    scored["RFM_Total"] = scored[["R_Score", "F_Score", "M_Score"]].sum(axis=1)
    return scored

