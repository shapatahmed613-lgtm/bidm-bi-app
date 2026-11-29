# 📊 Global Electronics Retailer — Executive BI Dashboard

An interactive business-intelligence dashboard for a global electronics retailer, built with **Streamlit** and **Plotly**.
Course: BIDM – Section 5, Assignment 3.

🔗 **Live app:** https://bidm-bi-app-jjdh8a4szispcntappppjgub.streamlit.app/

## Screenshots
![Overview: KPIs, filters and automated insights](screenshots/overview.png)
![Trend: monthly revenue and profit margin](screenshots/trend.png)

## Dataset
[Maven Analytics – Global Electronics Retailer](https://mavenanalytics.io/data-playground): 62,884 order lines from Jan 2016 to Feb 2021.
All 6 raw CSV files are in `data/`. The Sales, Products, Stores and Customers tables are joined **in code** inside `app.py` (cached with `@st.cache_data`).
Revenue = quantity × unit price and profit = quantity × (unit price − unit cost), both in USD. Prices are already in USD, so the `Exchange_Rates` table is kept for reference only.

## Features
- **4 sidebar filters:** order date range, store country, product category, customer continent (empty selections show a warning instead of an error)
- **5 KPI cards:** revenue, profit, profit margin, orders, average order value, each with a change versus the previous period of equal length
- **Interactive Plotly charts:**
  - dual-axis monthly revenue and margin trend
  - ranked category bar colored by margin
  - channel mix donut (online vs in-store)
  - price vs volume bubble scatter with OLS trend line
  - Country → Category → Subcategory sunburst
  - online delivery-time box plot
- **Store-country scorecard** with progress bars and 6-month sparklines
- **Automated insights:** top market and category, alerts for categories losing more than 15% of revenue, slow-delivery warning
- **CSV download** of the filtered data
- OLAP operations: slice and dice (filters), roll-up and drill-down (sunburst)

## Run locally
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Key findings and business recommendations
1. **Recover the categories that collapsed in 2020.** Total revenue fell from about $18.3M in 2019 to $9.3M in 2020. In the last 12 months of the data (22 Feb 2020 – 20 Feb 2021), revenue is down 63% versus the previous period, and Audio (−73.5%), Home Appliances (−72.7%) and Games & Toys (−65.4%) fell the most. Review stock, pricing and promotions for these categories first.
2. **Scale the online channel.** Online brings only about 20% of revenue, yet it earns the same margin as stores (about 58%) and delivers in roughly 4 days on average. Shifting marketing budget and offers toward online reduces dependence on physical stores.
3. **Reduce concentration risk.** The US generates about 43% of revenue (45% in the last 12 months) and Computers about 35% (41% in the last 12 months). Margins are almost identical across countries (58–59%), so growing smaller markets such as France, the Netherlands and Italy is as profitable as growing the US.

## Tech stack
Python, pandas, NumPy, Streamlit, Plotly

## Project structure
```
app.py                  the whole dashboard: loading, joining, KPIs, charts
data/                   raw Maven CSV files
screenshots/            images used in this README
requirements.txt        dependencies
.streamlit/config.toml  dark executive theme
.gitignore
```
