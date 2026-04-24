"""Export a Vercel-ready static Customer 360 dashboard."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from customer360.data_cleaning import clean_transactions, load_transactions
from customer360.insights import calculate_kpis, generate_business_insights
from customer360.rfm_calculation import calculate_rfm, score_rfm
from customer360.segmentation import add_kmeans_clusters, assign_segments, build_segment_summary


DATA_PATH = ROOT / "data" / "sample_transactions.csv"
DIST_DIR = ROOT / "dist"


def _records(frame: pd.DataFrame) -> list[dict]:
    result = frame.copy()
    for column in result.select_dtypes(include=["datetime64[ns]"]).columns:
        result[column] = result[column].dt.strftime("%Y-%m-%d")
    return result.to_dict(orient="records")


def build_payload() -> dict:
    transactions = clean_transactions(load_transactions(DATA_PATH))
    customers = add_kmeans_clusters(assign_segments(score_rfm(calculate_rfm(transactions))))
    customer_segments = customers[["CustomerID", "Segment"]]
    transactions_with_segments = transactions.merge(customer_segments, on="CustomerID", how="left")
    summary = build_segment_summary(customers)
    kpis = calculate_kpis(customers, transactions)

    return {
        "generatedAt": pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "dateMin": transactions["InvoiceDate"].min().strftime("%Y-%m-%d"),
        "dateMax": transactions["InvoiceDate"].max().strftime("%Y-%m-%d"),
        "countries": sorted(transactions["Country"].dropna().unique().tolist()),
        "segments": ["Champions", "Loyal Customers", "Potential Loyalists", "At Risk", "Lost Customers"],
        "kpis": kpis,
        "insights": generate_business_insights(customers),
        "segmentSummary": _records(summary),
        "customers": _records(customers),
        "transactions": _records(
            transactions_with_segments[
                [
                    "CustomerID",
                    "InvoiceDate",
                    "TransactionID",
                    "Quantity",
                    "UnitPrice",
                    "TotalAmount",
                    "Country",
                    "Segment",
                ]
            ]
        ),
    }


def render_html(payload: dict) -> str:
    payload_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Customer 360 Analytics</title>
  <style>
    :root {{
      --bg: #f7f8fb;
      --panel: #ffffff;
      --ink: #17202a;
      --muted: #667085;
      --line: #d9dee7;
      --accent: #136f63;
      --accent-2: #4f7cac;
      --gold: #d6a437;
      --risk: #c75d2c;
      --lost: #7f1d1d;
      --shadow: 0 10px 28px rgba(22, 34, 51, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--ink);
      letter-spacing: 0;
    }}
    button, input, select {{ font: inherit; }}
    .shell {{ max-width: 1480px; margin: 0 auto; padding: 24px; }}
    header {{ display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; margin-bottom: 20px; }}
    h1 {{ margin: 0; font-size: clamp(28px, 4vw, 46px); line-height: 1.04; }}
    h2 {{ margin: 0 0 14px; font-size: 18px; }}
    p {{ color: var(--muted); line-height: 1.55; }}
    .updated {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
    .layout {{ display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 20px; }}
    aside, .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    aside {{ padding: 18px; align-self: start; position: sticky; top: 18px; }}
    label {{ display: block; margin: 14px 0 6px; font-weight: 700; font-size: 13px; color: #344054; }}
    input, select {{
      width: 100%;
      min-height: 40px;
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 8px 10px;
      background: #fff;
      color: var(--ink);
    }}
    select[multiple] {{ min-height: 132px; }}
    .button-row {{ display: flex; gap: 8px; margin-top: 14px; }}
    .ghost {{
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 7px;
      min-height: 40px;
      padding: 8px 10px;
      cursor: pointer;
    }}
    .ghost:hover {{ border-color: var(--accent); color: var(--accent); }}
    .main {{ min-width: 0; }}
    .kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .kpi {{ padding: 16px; transition: transform 140ms ease, box-shadow 140ms ease; }}
    .kpi:hover {{ transform: translateY(-2px); box-shadow: 0 14px 34px rgba(22, 34, 51, 0.11); }}
    .kpi span {{ color: var(--muted); font-size: 13px; }}
    .kpi strong {{ display: block; margin-top: 8px; font-size: clamp(24px, 3vw, 36px); }}
    .grid-2 {{ display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(340px, 0.85fr); gap: 18px; margin-bottom: 18px; }}
    .card {{ padding: 18px; min-width: 0; }}
    .insights {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .insight {{ border-left: 4px solid var(--accent); padding: 14px; background: #eef7f5; border-radius: 8px; color: #21433f; }}
    svg {{ width: 100%; display: block; overflow: visible; }}
    .axis {{ fill: var(--muted); font-size: 12px; }}
    .bar {{ transition: opacity 140ms ease; }}
    .bar:hover {{ opacity: 0.75; }}
    .donut-wrap {{ display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 20px; align-items: center; }}
    .donut {{
      width: 190px;
      aspect-ratio: 1;
      border-radius: 50%;
      background: conic-gradient(var(--accent) 0 20%, var(--accent-2) 20% 40%, var(--gold) 40% 60%, var(--risk) 60% 80%, var(--lost) 80% 100%);
      position: relative;
    }}
    .donut::after {{ content: ""; position: absolute; inset: 44px; background: #fff; border-radius: 50%; }}
    .legend {{ display: grid; gap: 8px; }}
    .legend-row {{ display: flex; justify-content: space-between; gap: 12px; color: var(--muted); font-size: 13px; }}
    .swatch {{ width: 10px; height: 10px; border-radius: 2px; display: inline-block; margin-right: 8px; }}
    .heatmap {{ display: grid; grid-template-columns: 42px repeat(5, 1fr); gap: 6px; align-items: stretch; }}
    .heat-cell, .heat-label {{ min-height: 46px; border-radius: 6px; display: grid; place-items: center; font-size: 12px; }}
    .heat-label {{ color: var(--muted); }}
    .heat-cell {{ color: #08312c; background: #dff1ef; border: 1px solid rgba(19,111,99,0.18); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 10px; border-bottom: 1px solid var(--line); text-align: left; white-space: nowrap; }}
    th {{ color: #344054; background: #f4f6f8; position: sticky; top: 0; }}
    .table-wrap {{ max-height: 430px; overflow: auto; border: 1px solid var(--line); border-radius: 8px; }}
    .tooltip {{ position: fixed; pointer-events: none; background: #101828; color: #fff; padding: 8px 10px; border-radius: 6px; font-size: 12px; opacity: 0; transform: translate(-50%, -120%); transition: opacity 100ms ease; z-index: 50; max-width: 260px; }}
    @media (max-width: 1020px) {{
      .layout {{ grid-template-columns: 1fr; }}
      aside {{ position: static; }}
      .kpis, .insights, .grid-2 {{ grid-template-columns: 1fr; }}
      header {{ flex-direction: column; }}
      .updated {{ white-space: normal; }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <header>
      <div>
        <h1>Customer 360 Analytics and Segmentation</h1>
        <p>RFM-powered customer intelligence for revenue growth, retention, lifecycle targeting, and executive decision support.</p>
      </div>
      <div class="updated">Generated <span id="generatedAt"></span></div>
    </header>
    <div class="layout">
      <aside>
        <h2>Filters</h2>
        <label for="startDate">Start date</label>
        <input id="startDate" type="date">
        <label for="endDate">End date</label>
        <input id="endDate" type="date">
        <label for="countryFilter">Region / country</label>
        <select id="countryFilter" multiple></select>
        <label for="segmentFilter">Segment</label>
        <select id="segmentFilter" multiple></select>
        <div class="button-row">
          <button class="ghost" id="selectAll">Select all</button>
          <button class="ghost" id="reset">Reset</button>
        </div>
      </aside>
      <main class="main">
        <section class="kpis" id="kpis"></section>
        <section class="insights" id="insights"></section>
        <section class="grid-2">
          <div class="card"><h2>Customers by Segment</h2><div id="barChart"></div></div>
          <div class="card"><h2>Revenue Contribution</h2><div class="donut-wrap"><div class="donut" id="donut"></div><div class="legend" id="donutLegend"></div></div></div>
        </section>
        <section class="grid-2">
          <div class="card"><h2>Purchase Trends Over Time</h2><div id="lineChart"></div></div>
          <div class="card"><h2>RFM Distribution</h2><div class="heatmap" id="heatmap"></div></div>
        </section>
        <section class="card">
          <h2>Customer Drill-Down</h2>
          <div class="table-wrap"><table><thead><tr><th>Customer</th><th>Country</th><th>Segment</th><th>RFM</th><th>Recency</th><th>Frequency</th><th>Monetary</th><th>Cluster</th></tr></thead><tbody id="customerRows"></tbody></table></div>
        </section>
      </main>
    </div>
  </div>
  <div class="tooltip" id="tooltip"></div>
  <script>
    const DATA = {payload_json};
    const colors = {{
      "Champions": "#136f63",
      "Loyal Customers": "#4f7cac",
      "Potential Loyalists": "#d6a437",
      "At Risk": "#c75d2c",
      "Lost Customers": "#7f1d1d"
    }};
    const money = value => "$" + Math.round(value || 0).toLocaleString();
    const pct = value => ((value || 0) * 100).toFixed(1) + "%";
    const tooltip = document.getElementById("tooltip");

    function selectedValues(id) {{
      return Array.from(document.getElementById(id).selectedOptions).map(option => option.value);
    }}

    function showTip(event, html) {{
      tooltip.innerHTML = html;
      tooltip.style.left = event.clientX + "px";
      tooltip.style.top = event.clientY + "px";
      tooltip.style.opacity = 1;
    }}
    function hideTip() {{ tooltip.style.opacity = 0; }}

    function groupBy(records, keyFn) {{
      return records.reduce((acc, row) => {{
        const key = keyFn(row);
        acc[key] = acc[key] || [];
        acc[key].push(row);
        return acc;
      }}, {{}});
    }}

    function getFiltered() {{
      const start = document.getElementById("startDate").value;
      const end = document.getElementById("endDate").value;
      const countries = new Set(selectedValues("countryFilter"));
      const segments = new Set(selectedValues("segmentFilter"));
      const transactions = DATA.transactions.filter(row =>
        row.InvoiceDate >= start && row.InvoiceDate <= end && countries.has(row.Country) && segments.has(row.Segment)
      );
      const activeCustomers = new Set(transactions.map(row => row.CustomerID));
      const customers = DATA.customers.filter(row => activeCustomers.has(row.CustomerID) && segments.has(row.Segment));
      return {{ transactions, customers }};
    }}

    function renderKpis(customers, transactions) {{
      const revenue = customers.reduce((sum, row) => sum + row.Monetary, 0);
      const total = customers.length;
      const avg = total ? revenue / total : 0;
      const retention = total ? customers.filter(row => row.Frequency > 1).length / total : 0;
      const dates = transactions.map(row => new Date(row.InvoiceDate));
      const days = dates.length ? Math.max((Math.max(...dates) - Math.min(...dates)) / 86400000, 1) : 1;
      const clv = avg * (365 / days) * 2.5;
      const cards = [
        ["Total Customers", total.toLocaleString()],
        ["Avg Revenue / Customer", money(avg)],
        ["Approx. CLV", money(clv)],
        ["Retention Rate", pct(retention)]
      ];
      document.getElementById("kpis").innerHTML = cards.map(([label, value]) => `<div class="card kpi"><span>${{label}}</span><strong>${{value}}</strong></div>`).join("");
    }}

    function renderInsights(customers) {{
      if (!customers.length) {{
        document.getElementById("insights").innerHTML = `<div class="insight">No customers match the current filters.</div>`;
        return;
      }}
      const bySegment = groupBy(customers, row => row.Segment);
      const revenueRows = Object.entries(bySegment).map(([segment, rows]) => [segment, rows.reduce((sum, row) => sum + row.Monetary, 0), rows.length]).sort((a, b) => b[1] - a[1]);
      const risk = customers.filter(row => row.Segment === "At Risk" || row.Segment === "Lost Customers").length;
      const topCustomers = [...customers].sort((a, b) => b.Monetary - a.Monetary).slice(0, 5).map(row => row.CustomerID).join(", ");
      const insights = [
        `${{revenueRows[0][0]}} is the highest revenue-generating segment at ${{money(revenueRows[0][1])}}.`,
        `${{risk.toLocaleString()}} customers are in churn-risk segments; prioritize retention and win-back journeys.`,
        `Most valuable customers by spend: ${{topCustomers}}.`
      ];
      document.getElementById("insights").innerHTML = insights.map(text => `<div class="insight">${{text}}</div>`).join("");
    }}

    function segmentSummary(customers) {{
      const bySegment = groupBy(customers, row => row.Segment);
      return DATA.segments.map(segment => {{
        const rows = bySegment[segment] || [];
        return {{ segment, customers: rows.length, revenue: rows.reduce((sum, row) => sum + row.Monetary, 0) }};
      }}).filter(row => row.customers > 0);
    }}

    function renderBars(summary) {{
      const width = 720, height = 320, left = 150, right = 26, rowH = 44;
      const max = Math.max(...summary.map(row => row.customers), 1);
      const svgHeight = Math.max(120, summary.length * rowH + 40);
      const bars = summary.map((row, index) => {{
        const y = 18 + index * rowH;
        const w = ((width - left - right) * row.customers) / max;
        return `<text class="axis" x="0" y="${{y + 22}}">${{row.segment}}</text>
          <rect class="bar" x="${{left}}" y="${{y}}" width="${{w}}" height="28" rx="4" fill="${{colors[row.segment]}}" data-tip="${{row.segment}}<br>${{row.customers.toLocaleString()}} customers<br>${{money(row.revenue)}} revenue"></rect>
          <text class="axis" x="${{left + w + 8}}" y="${{y + 19}}">${{row.customers.toLocaleString()}}</text>`;
      }}).join("");
      document.getElementById("barChart").innerHTML = `<svg viewBox="0 0 ${{width}} ${{svgHeight}}">${{bars}}</svg>`;
      document.querySelectorAll(".bar").forEach(el => {{
        el.addEventListener("mousemove", event => showTip(event, el.dataset.tip));
        el.addEventListener("mouseleave", hideTip);
      }});
    }}

    function renderDonut(summary) {{
      const total = summary.reduce((sum, row) => sum + row.revenue, 0) || 1;
      let cursor = 0;
      const stops = summary.map(row => {{
        const start = cursor;
        cursor += (row.revenue / total) * 100;
        return `${{colors[row.segment]}} ${{start}}% ${{cursor}}%`;
      }}).join(", ");
      document.getElementById("donut").style.background = `conic-gradient(${{stops}})`;
      document.getElementById("donutLegend").innerHTML = summary.map(row => `
        <div class="legend-row"><span><span class="swatch" style="background:${{colors[row.segment]}}"></span>${{row.segment}}</span><strong>${{pct(row.revenue / total)}}</strong></div>
      `).join("");
    }}

    function renderLine(transactions) {{
      const byMonth = groupBy(transactions, row => row.InvoiceDate.slice(0, 7));
      const rows = Object.entries(byMonth).map(([month, items]) => ({{
        month,
        revenue: items.reduce((sum, row) => sum + row.TotalAmount, 0),
        orders: new Set(items.map(row => row.TransactionID)).size
      }})).sort((a, b) => a.month.localeCompare(b.month));
      const width = 720, height = 320, pad = 42;
      const maxRevenue = Math.max(...rows.map(row => row.revenue), 1);
      const points = rows.map((row, index) => {{
        const x = pad + (rows.length <= 1 ? 0 : index * (width - pad * 2) / (rows.length - 1));
        const y = height - pad - (row.revenue / maxRevenue) * (height - pad * 2);
        return {{ ...row, x, y }};
      }});
      const line = points.map(point => `${{point.x}},${{point.y}}`).join(" ");
      const circles = points.map(point => `<circle cx="${{point.x}}" cy="${{point.y}}" r="4" fill="#136f63" data-tip="${{point.month}}<br>${{money(point.revenue)}} revenue<br>${{point.orders}} orders"></circle>`).join("");
      const xLabels = points.filter((_, index) => index % Math.ceil(points.length / 6 || 1) === 0).map(point => `<text class="axis" x="${{point.x - 16}}" y="${{height - 12}}">${{point.month}}</text>`).join("");
      document.getElementById("lineChart").innerHTML = `<svg viewBox="0 0 ${{width}} ${{height}}"><polyline fill="none" stroke="#136f63" stroke-width="3" points="${{line}}"></polyline>${{circles}}${{xLabels}}<text class="axis" x="0" y="18">${{money(maxRevenue)}}</text></svg>`;
      document.querySelectorAll("#lineChart circle").forEach(el => {{
        el.addEventListener("mousemove", event => showTip(event, el.dataset.tip));
        el.addEventListener("mouseleave", hideTip);
      }});
    }}

    function renderHeatmap(customers) {{
      const counts = {{}};
      customers.forEach(row => {{
        const key = `${{row.R_Score}}-${{row.F_Score}}`;
        counts[key] = (counts[key] || 0) + 1;
      }});
      const max = Math.max(...Object.values(counts), 1);
      let html = `<div></div>${{[1,2,3,4,5].map(f => `<div class="heat-label">F${{f}}</div>`).join("")}}`;
      [5,4,3,2,1].forEach(r => {{
        html += `<div class="heat-label">R${{r}}</div>`;
        [1,2,3,4,5].forEach(f => {{
          const value = counts[`${{r}}-${{f}}`] || 0;
          const alpha = 0.16 + 0.72 * (value / max);
          html += `<div class="heat-cell" style="background:rgba(19,111,99,${{alpha}})" data-tip="R${{r}} / F${{f}}<br>${{value.toLocaleString()}} customers">${{value}}</div>`;
        }});
      }});
      document.getElementById("heatmap").innerHTML = html;
      document.querySelectorAll(".heat-cell").forEach(el => {{
        el.addEventListener("mousemove", event => showTip(event, el.dataset.tip));
        el.addEventListener("mouseleave", hideTip);
      }});
    }}

    function renderTable(customers) {{
      const rows = [...customers].sort((a, b) => b.Monetary - a.Monetary).slice(0, 80);
      document.getElementById("customerRows").innerHTML = rows.map(row => `
        <tr><td>${{row.CustomerID}}</td><td>${{row.Country}}</td><td>${{row.Segment}}</td><td>${{row.RFM_Score}}</td><td>${{row.Recency}}</td><td>${{row.Frequency}}</td><td>${{money(row.Monetary)}}</td><td>${{row.Cluster}}</td></tr>
      `).join("");
    }}

    function render() {{
      const {{ transactions, customers }} = getFiltered();
      const summary = segmentSummary(customers);
      renderKpis(customers, transactions);
      renderInsights(customers);
      renderBars(summary);
      renderDonut(summary);
      renderLine(transactions);
      renderHeatmap(customers);
      renderTable(customers);
    }}

    function fillSelect(id, values) {{
      document.getElementById(id).innerHTML = values.map(value => `<option value="${{value}}" selected>${{value}}</option>`).join("");
    }}

    document.getElementById("generatedAt").textContent = DATA.generatedAt;
    document.getElementById("startDate").value = DATA.dateMin;
    document.getElementById("endDate").value = DATA.dateMax;
    fillSelect("countryFilter", DATA.countries);
    fillSelect("segmentFilter", DATA.segments);
    ["startDate", "endDate", "countryFilter", "segmentFilter"].forEach(id => document.getElementById(id).addEventListener("change", render));
    document.getElementById("selectAll").addEventListener("click", () => {{
      ["countryFilter", "segmentFilter"].forEach(id => Array.from(document.getElementById(id).options).forEach(option => option.selected = true));
      render();
    }});
    document.getElementById("reset").addEventListener("click", () => {{
      document.getElementById("startDate").value = DATA.dateMin;
      document.getElementById("endDate").value = DATA.dateMax;
      ["countryFilter", "segmentFilter"].forEach(id => Array.from(document.getElementById(id).options).forEach(option => option.selected = true));
      render();
    }});
    render();
  </script>
</body>
</html>
"""


def main() -> None:
    DIST_DIR.mkdir(exist_ok=True)
    (DIST_DIR / "index.html").write_text(render_html(build_payload()), encoding="utf-8")
    (DIST_DIR / "package.json").write_text(
        json.dumps(
            {
                "name": "customer-360-analytics-dashboard",
                "private": True,
                "version": "1.0.0",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
