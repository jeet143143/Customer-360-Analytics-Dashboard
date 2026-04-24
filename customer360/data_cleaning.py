"""Data cleaning utilities for e-commerce transaction data."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "CustomerID",
    "InvoiceDate",
    "TransactionID",
    "Quantity",
    "UnitPrice",
    "Country",
}


def load_transactions(path: str | Path) -> pd.DataFrame:
    """Load raw transaction data from CSV."""
    return pd.read_csv(path)


def clean_transactions(raw_transactions: pd.DataFrame) -> pd.DataFrame:
    """Clean transactions and return analysis-ready records.

    The cleaner enforces the requested schema, removes invalid rows and
    duplicates, converts dates and numeric fields, and calculates TotalAmount
    when it is absent or unusable.
    """
    missing = REQUIRED_COLUMNS - set(raw_transactions.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    transactions = raw_transactions.copy()
    transactions.columns = transactions.columns.str.strip()

    transactions["CustomerID"] = transactions["CustomerID"].astype("string").str.strip()
    transactions["TransactionID"] = transactions["TransactionID"].astype("string").str.strip()
    transactions["Country"] = (
        transactions["Country"].astype("string").str.strip().replace("", pd.NA).fillna("Unknown")
    )

    transactions["InvoiceDate"] = pd.to_datetime(transactions["InvoiceDate"], errors="coerce")
    transactions["Quantity"] = pd.to_numeric(transactions["Quantity"], errors="coerce")
    transactions["UnitPrice"] = pd.to_numeric(transactions["UnitPrice"], errors="coerce")

    if "TotalAmount" not in transactions.columns:
        transactions["TotalAmount"] = np.nan
    transactions["TotalAmount"] = pd.to_numeric(transactions["TotalAmount"], errors="coerce")

    computed_total = transactions["Quantity"] * transactions["UnitPrice"]
    transactions["TotalAmount"] = transactions["TotalAmount"].where(
        transactions["TotalAmount"].notna(), computed_total
    )

    transactions = transactions.dropna(
        subset=["CustomerID", "TransactionID", "InvoiceDate", "Quantity", "UnitPrice", "TotalAmount"]
    )
    transactions = transactions[
        (transactions["CustomerID"] != "")
        & (transactions["TransactionID"] != "")
        & (transactions["Quantity"] > 0)
        & (transactions["UnitPrice"] >= 0)
        & (transactions["TotalAmount"] >= 0)
    ]

    transactions = transactions.drop_duplicates()
    transactions = transactions.sort_values(["InvoiceDate", "TransactionID"]).reset_index(drop=True)

    return transactions[
        [
            "CustomerID",
            "InvoiceDate",
            "TransactionID",
            "Quantity",
            "UnitPrice",
            "TotalAmount",
            "Country",
        ]
    ]

