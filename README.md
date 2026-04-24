# Customer 360 Analytics and Segmentation Dashboard

An end-to-end analytics application for e-commerce customer intelligence. It cleans transaction data, calculates RFM metrics, assigns business segments, generates insights, and presents the results in an interactive Streamlit dashboard.

## What It Does

- Cleans raw transaction data by removing duplicates, fixing data types, handling missing values, and calculating `TotalAmount`.
- Calculates RFM metrics per customer:
  - `Recency`: days since the customer's most recent purchase.
  - `Frequency`: number of unique transactions.
  - `Monetary`: total customer spend.
- Scores each RFM metric from 1 to 5 and combines them into an `RFM_Score`.
- Assigns practical segments: Champions, Loyal Customers, Potential Loyalists, At Risk, and Lost Customers.
- Adds optional lightweight K-Means clustering for an alternate behavioral view.
- Generates executive insights and recommended campaign actions.

## Project Structure

```text
.
├── app.py
├── customer360/
│   ├── data_cleaning.py
│   ├── insights.py
│   ├── rfm_calculation.py
│   └── segmentation.py
├── data/
│   └── sample_transactions.csv
├── scripts/
│   └── generate_sample_data.py
├── tests/
│   └── test_rfm_pipeline.py
├── requirements.txt
└── README.md
```

## Dashboard Features

- KPI cards for total customers, average revenue per customer, approximate CLV, and retention rate.
- Segment filters, country filters, and date range filters.
- Bar chart for customers by segment.
- Donut chart for revenue contribution by segment.
- Line chart for weekly purchase trends.
- RFM heatmap for recency and frequency distribution.
- Customer drill-down table with downloadable segmented customers.

## Business Logic

RFM analysis ranks customers by how recently they purchased, how often they purchase, and how much they spend. Recent, frequent, high-spend customers receive stronger scores, so an `RFM_Score` of `555` represents the strongest customers.

Segmentation rules translate the scores into actions:

- `Champions`: recent, frequent, and high-spend customers. Protect with loyalty rewards and referral campaigns.
- `Loyal Customers`: frequent and meaningful spenders. Use cross-sell, bundles, and early access.
- `Potential Loyalists`: recent customers with growing frequency. Nudge toward the next purchase.
- `At Risk`: previously valuable customers whose recency is weakening. Trigger retention outreach.
- `Lost Customers`: low recency and low frequency. Use low-cost reactivation before large discounts.

Approximate CLV is estimated as annualized average revenue per customer multiplied by a 2.5-year assumed customer lifespan. In a production consulting engagement, this should be replaced with margin, cohort retention, and acquisition-cost-adjusted CLV.

## How To Run

```bash
python3 scripts/generate_sample_data.py
python3 -m streamlit run app.py
```

Then open the local URL shown by Streamlit, usually `http://localhost:8501`.

## Static Deployment

For static hosting providers such as Vercel, export the browser-only dashboard:

```bash
python3 scripts/export_static_dashboard.py
```

This writes `dist/index.html`, a standalone dashboard generated from the same RFM pipeline.

## Run Tests

```bash
python3 -m unittest discover
```

## Dataset

The generated dataset uses realistic e-commerce fields:

- `CustomerID`
- `InvoiceDate`
- `TransactionID`
- `Quantity`
- `UnitPrice`
- `TotalAmount`
- `Country`

The generator intentionally adds a small amount of duplicate and incomplete data so the cleaning pipeline behaves like a real-world analytics workflow.
