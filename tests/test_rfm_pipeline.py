from __future__ import annotations

import unittest

import pandas as pd

from customer360.data_cleaning import clean_transactions
from customer360.rfm_calculation import calculate_rfm, score_rfm
from customer360.segmentation import assign_segments


class RFMPipelineTest(unittest.TestCase):
    def test_cleaning_calculates_total_and_removes_bad_rows(self) -> None:
        raw = pd.DataFrame(
            [
                {
                    "CustomerID": "C1",
                    "InvoiceDate": "2026-01-01",
                    "TransactionID": "T1",
                    "Quantity": 2,
                    "UnitPrice": 10,
                    "Country": "United States",
                },
                {
                    "CustomerID": None,
                    "InvoiceDate": "bad-date",
                    "TransactionID": "T2",
                    "Quantity": -1,
                    "UnitPrice": 10,
                    "Country": "United States",
                },
            ]
        )

        cleaned = clean_transactions(raw)

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned.loc[0, "TotalAmount"], 20)

    def test_rfm_scoring_and_segmentation(self) -> None:
        transactions = pd.DataFrame(
            [
                ["C1", "2026-03-28", "T1", 1, 100, 100, "United States"],
                ["C1", "2026-03-29", "T2", 1, 120, 120, "United States"],
                ["C1", "2026-03-30", "T3", 1, 140, 140, "United States"],
                ["C2", "2026-01-01", "T4", 1, 20, 20, "Germany"],
                ["C3", "2025-09-01", "T5", 1, 10, 10, "France"],
            ],
            columns=[
                "CustomerID",
                "InvoiceDate",
                "TransactionID",
                "Quantity",
                "UnitPrice",
                "TotalAmount",
                "Country",
            ],
        )
        cleaned = clean_transactions(transactions)
        rfm = calculate_rfm(cleaned, as_of_date=pd.Timestamp("2026-04-01"))
        segmented = assign_segments(score_rfm(rfm))

        c1 = segmented[segmented["CustomerID"] == "C1"].iloc[0]
        self.assertEqual(c1["Frequency"], 3)
        self.assertEqual(c1["Monetary"], 360)
        self.assertGreaterEqual(c1["R_Score"], 4)
        self.assertIn(c1["Segment"], ["Champions", "Loyal Customers"])


if __name__ == "__main__":
    unittest.main()
