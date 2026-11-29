# 📊 US Superstore — Executive BI Dashboard

Interactive BI dashboard (Streamlit + Plotly) built for BIDM Assignment 3.

**Live app:** https://bidm-bi-app-lvtqcxgx57wwemcxysbyqb.streamlit.app/

![Dashboard screenshot](screenshot.png)

![Comparison tab](screenshot-comparison.png)

![Drill-down tab](screenshot-drilldown.png)

## Dataset
Real dataset: **Superstore Sales** (Kaggle — [Sales Forecasting by rohitsahoo](https://www.kaggle.com/datasets/rohitsahoo/sales-forecasting)).
9,800 order lines, Jan 2015 – Dec 2018, US regions, 3 categories / 17 sub-categories, 3 customer segments, 4 ship modes.
Cleaned file: `data/superstore_sales.csv` (dates parsed, customer names removed).
The dataset contains sales only (no profit or cost), so the KPIs focus on sales, orders, basket size and delivery time.

## Features
- Sidebar filters: order date range, region, category, customer segment, ship mode (OLAP slice & dice) with empty-state handling
- 4 KPI cards with period-over-period deltas (Sales, Orders, Avg Order Value, Avg Delivery Time)
- Plotly visuals: dual-axis monthly trend, ranked sub-category bars, region donut, delivery-days box plot, state-level bubble scatter + OLS trendline, region → category → sub-category sunburst drill-down
- Automated insight / alert callouts (top region, sales decline, category drop, delivery target)
- Region scorecard with progress bars + sparklines, and filtered CSV download

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1      # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

## Top business recommendations
1. **Double down on Technology and Office Supplies.** In 2018 Technology grew 21.4% and Office Supplies 31.8% over 2017, while Furniture grew only 8.4%. Phones and Chairs are the biggest sub-categories overall, so keep them well stocked.
2. **Grow the South region.** West (31.4%) and East (29.6%) generate over 60% of sales, while South contributes only 17.2%. Targeted campaigns and local promotions could close the gap.
3. **Speed up Standard Class delivery.** Standard Class takes about 5.0 days on average versus 2.2 for First Class, and it covers about 60% of order lines, so it drives the overall average of 3.96 days against our 4-day target. Reducing its lead time is the most effective way to improve delivery performance.

## Project structure
```
app.py                    # Streamlit dashboard
data/superstore_sales.csv # cleaned dataset
requirements.txt          # dependencies
.streamlit/config.toml    # dark theme
```
