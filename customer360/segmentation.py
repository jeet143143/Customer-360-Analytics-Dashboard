"""Customer segmentation and optional clustering."""

from __future__ import annotations

import numpy as np
import pandas as pd


SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Lost Customers",
]


def assign_segments(scored_rfm: pd.DataFrame) -> pd.DataFrame:
    """Assign business-friendly customer segments from RFM scores."""
    segmented = scored_rfm.copy()
    if segmented.empty:
        segmented["Segment"] = pd.Series(dtype="object")
        return segmented

    conditions = [
        (segmented["R_Score"] >= 4) & (segmented["F_Score"] >= 4) & (segmented["M_Score"] >= 4),
        (segmented["F_Score"] >= 4) & (segmented["M_Score"] >= 3),
        (segmented["R_Score"] >= 4) & (segmented["F_Score"].between(2, 3)),
        (segmented["R_Score"].between(2, 3)) & (segmented["F_Score"] >= 3),
        (segmented["R_Score"] <= 2) & (segmented["F_Score"] <= 2),
    ]
    choices = [
        "Champions",
        "Loyal Customers",
        "Potential Loyalists",
        "At Risk",
        "Lost Customers",
    ]
    segmented["Segment"] = np.select(conditions, choices, default="At Risk")
    segmented["Segment"] = pd.Categorical(segmented["Segment"], categories=SEGMENT_ORDER, ordered=True)
    return segmented.sort_values(["Segment", "Monetary"], ascending=[True, False]).reset_index(drop=True)


def build_segment_summary(segmented_rfm: pd.DataFrame) -> pd.DataFrame:
    """Summarize customer count, revenue, and average RFM metrics by segment."""
    if segmented_rfm.empty:
        return pd.DataFrame(
            columns=[
                "Segment",
                "Customers",
                "Revenue",
                "AvgRecency",
                "AvgFrequency",
                "AvgMonetary",
                "RevenueShare",
            ]
        )

    summary = (
        segmented_rfm.groupby("Segment", observed=False)
        .agg(
            Customers=("CustomerID", "nunique"),
            Revenue=("Monetary", "sum"),
            AvgRecency=("Recency", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgMonetary=("Monetary", "mean"),
        )
        .reset_index()
    )
    summary = summary[summary["Customers"] > 0]
    total_revenue = summary["Revenue"].sum()
    summary["RevenueShare"] = np.where(total_revenue > 0, summary["Revenue"] / total_revenue, 0)
    return summary


def add_kmeans_clusters(segmented_rfm: pd.DataFrame, k: int = 4, iterations: int = 75) -> pd.DataFrame:
    """Add lightweight K-Means clusters using Recency, Frequency, and Monetary.

    This avoids a scikit-learn dependency while still providing a useful
    advanced segmentation comparison for the dashboard.
    """
    clustered = segmented_rfm.copy()
    if len(clustered) < k:
        clustered["Cluster"] = "Cluster 1"
        return clustered

    features = clustered[["Recency", "Frequency", "Monetary"]].astype(float).to_numpy()
    std = features.std(axis=0)
    std[std == 0] = 1
    normalized = (features - features.mean(axis=0)) / std

    quantile_positions = np.linspace(0, len(normalized) - 1, k).astype(int)
    order = np.argsort(clustered["RFM_Total"].to_numpy())
    centroids = normalized[order[quantile_positions]]

    labels = np.zeros(len(normalized), dtype=int)
    for _ in range(iterations):
        distances = ((normalized[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        new_labels = distances.argmin(axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for cluster_id in range(k):
            members = normalized[labels == cluster_id]
            if len(members):
                centroids[cluster_id] = members.mean(axis=0)

    clustered["Cluster"] = [f"Cluster {label + 1}" for label in labels]
    return clustered

