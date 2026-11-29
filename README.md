# 📊 Global Electronics Retailer — Executive BI Dashboard

Interactive business-intelligence dashboard built with **Streamlit + Plotly** (BIDM – Section 5, Assignment 3).

🔗 **Live app:** https://YOUR-APP-NAME.streamlit.app  <!-- replace after deploying -->

## Dataset
[Maven Analytics – Global Electronics Retailer](https://mavenanalytics.io/data-playground): 62,884 order lines (Jan 2016 – Feb 2021). All 6 raw Maven files live in `data/`. The Sales, Products, Stores and Customers tables are joined **in code** inside `app.py` (cached with `@st.cache_data`). Revenue = quantity × unit price and profit = quantity × (price − cost), in USD (list prices are already in USD, so the Exchange_Rates table is kept for reference only).

## Features
- **4 sidebar filters:** order date range, store country, product category, customer continent (with empty-state handling)
- **5 KPI cards** (revenue, profit, margin, orders, average order value) with deltas versus the previous period of equal length
- **Interactive Plotly charts:** dual-axis revenue/margin trend, ranked category bar, channel donut, price-vs-volume bubble scatter with OLS trend line, Country → Category → Subcategory sunburst, delivery-time box plot
- **Country scorecard** with progress bars and 6-month sparklines
- **Automated insights/alerts** (top market, categories losing >15% revenue, slow delivery)
- **CSV download** of the filtered data
- OLAP operations: slice and dice (filters), roll-up and drill-down (sunburst)

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

## Key findings & business recommendations
1. **Recover the categories that collapsed during 2020.** Total revenue fell from about $18.3M in 2019 to $9.3M in 2020. In the last 12 months of the data, Audio, Home Appliances and Games & Toys are each down 65–74% against the prior period. Review stock, pricing and promotions for these categories first.
2. **Scale the online channel.** Online brings only about 20% of revenue, yet it earns the same ~58% margin as stores and delivers in about 4 days on average. Shifting marketing budget and offers toward online reduces dependence on physical stores.
3. **Reduce concentration risk.** The US generates about 43% of revenue and Computers about 35%. Margins are almost identical across countries (~58–59%), so growing smaller markets such as France, the Netherlands and Italy is just as profitable as growing the US.

## Project structure
```
app.py                  the whole dashboard: loading, joining, KPIs, charts
data/                   all 6 raw Maven CSV files (Sales, Products, Stores, Customers, Exchange_Rates, Data_Dictionary)
requirements.txt        cloud dependencies
.streamlit/config.toml  dark executive theme
.gitignore
```
