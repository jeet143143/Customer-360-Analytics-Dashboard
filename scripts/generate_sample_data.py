"""Generate a deterministic realistic e-commerce transaction dataset."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


COUNTRIES = [
    "United Kingdom",
    "United States",
    "Germany",
    "France",
    "Netherlands",
    "Australia",
    "Spain",
    "Canada",
]

CUSTOMER_PROFILES = {
    "champion": {"share": 0.14, "orders": (10, 24), "recent": (1, 45), "price": (35, 120)},
    "loyal": {"share": 0.22, "orders": (6, 14), "recent": (20, 100), "price": (25, 90)},
    "potential": {"share": 0.2, "orders": (2, 7), "recent": (1, 65), "price": (18, 75)},
    "at_risk": {"share": 0.24, "orders": (3, 10), "recent": (95, 220), "price": (15, 70)},
    "lost": {"share": 0.2, "orders": (1, 5), "recent": (210, 420), "price": (10, 55)},
}


def make_dataset(output_path: Path, customer_count: int = 850, seed: int = 42) -> None:
    rng = np.random.default_rng(seed)
    end_date = pd.Timestamp("2026-03-31")
    rows = []
    transaction_number = 100000

    profile_names = list(CUSTOMER_PROFILES)
    profile_probs = [CUSTOMER_PROFILES[name]["share"] for name in profile_names]

    for index in range(customer_count):
        customer_id = f"C{index + 1:05d}"
        profile_name = rng.choice(profile_names, p=profile_probs)
        profile = CUSTOMER_PROFILES[profile_name]
        country = rng.choice(COUNTRIES, p=[0.34, 0.2, 0.12, 0.1, 0.07, 0.06, 0.06, 0.05])
        order_count = int(rng.integers(profile["orders"][0], profile["orders"][1] + 1))
        recency_days = int(rng.integers(profile["recent"][0], profile["recent"][1] + 1))
        last_purchase = end_date - pd.Timedelta(days=recency_days)

        purchase_offsets = sorted(rng.integers(0, min(540, recency_days + 365), size=order_count))
        for offset in purchase_offsets:
            invoice_date = last_purchase - pd.Timedelta(days=int(offset))
            if invoice_date < pd.Timestamp("2024-01-01"):
                invoice_date = pd.Timestamp("2024-01-01") + pd.Timedelta(days=int(rng.integers(0, 30)))
            line_items = int(rng.integers(1, 5))
            transaction_id = f"T{transaction_number}"
            transaction_number += 1

            for _ in range(line_items):
                quantity = int(rng.integers(1, 8))
                unit_price = round(float(rng.uniform(profile["price"][0], profile["price"][1])), 2)
                total_amount = round(quantity * unit_price, 2)
                rows.append(
                    {
                        "CustomerID": customer_id,
                        "InvoiceDate": invoice_date + pd.Timedelta(hours=int(rng.integers(8, 22))),
                        "TransactionID": transaction_id,
                        "Quantity": quantity,
                        "UnitPrice": unit_price,
                        "TotalAmount": total_amount,
                        "Country": country,
                    }
                )

    transactions = pd.DataFrame(rows).sample(frac=1, random_state=seed).reset_index(drop=True)

    # Add a tiny amount of realistic messiness so the cleaning pipeline earns its keep.
    duplicate_rows = transactions.sample(n=35, random_state=seed + 1)
    transactions = pd.concat([transactions, duplicate_rows], ignore_index=True)
    transactions.loc[transactions.sample(n=20, random_state=seed + 2).index, "TotalAmount"] = np.nan
    transactions.loc[transactions.sample(n=8, random_state=seed + 3).index, "Country"] = None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    transactions.to_csv(output_path, index=False)


if __name__ == "__main__":
    make_dataset(Path("data/sample_transactions.csv"))

