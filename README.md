# Zepto Supply Chain Dashboard

A Streamlit dashboard that analyzes Zepto's product catalog — pricing, stock levels, demand forecasts, and inventory health — all in one place.

Built using real product data scraped from Zepto's app, with demand history generated from actual prices and category patterns.

**Live demo →** [sales-insights-by-bishal.streamlit.app](https://sales-insights-by-bishal.streamlit.app/)

---

## What this does

Zepto sells 3,700+ products across 14 categories like Fruits & Vegetables, Dairy, Snacks, and Personal Care. Managing all of that inventory is tricky — you need to know which products are running out, which ones are over-discounted, and how demand is going to change next month.

This dashboard tries to answer those questions:

- Which products are about to go out of stock?
- Which categories have the worst out-of-stock rates?
- What does demand look like over the next 4–8 weeks?
- Which products drive most of the revenue (and which don't)?
- Where are the discount and pricing opportunities?

---

## Pages

**Overview** — Top-level numbers: total SKUs, revenue, average discount, OOS rate. Includes a weekly revenue trend chart and a breakdown of out-of-stock rates by category.

**Demand Forecasting** — Pick any of the 14 categories and see predicted daily order volumes for the next 4 or 8 weeks. The forecast is trained on 2 years of simulated demand data built from real Zepto prices.

**Pricing & Discounts** — Shows how Zepto prices its products: discount distribution across all SKUs, average MRP vs actual selling price by category, and the 20 most heavily discounted products.

**Inventory Planning** — Per-product stock health. Shows safety stock, reorder points, days of supply, and a stockout risk score. Filterable by category and risk level. You can download the reorder list as a CSV.

**ABC Analysis** — Classifies all products into A, B, and C tiers based on how much revenue they bring in. The Pareto curve shows how few products actually drive most of the sales.

**Recommendations** — Auto-generated action items: urgent restocks, categories with high OOS, overstock situations, and growth opportunities.

---

## Screenshots


### 1. Overview Dashboard
![Overview Dashboard](assets/overview.png)

### 2. Pricing & Discounts
![Pricing & Discounts](assets/pricing.png)

### 3. Demand Forecasting
![Demand Forecasting](assets/forecasting.png)

### 4. Inventory Planning
![Inventory Planning](assets/inventory.png)

### 5. ABC Analysis
![ABC Analysis](assets/abc.png)

### 6. Recommendations
![Recommendations](assets/recommendation.png)


---

## Terms explained

These are the supply chain terms you'll see throughout the dashboard:

**SKU** (Stock Keeping Unit) — Just a name for one specific product variant. "Amul Butter 500g" and "Amul Butter 100g" are two different SKUs even though they're the same product.

**MRP** (Maximum Retail Price) — The printed price on the packaging. Zepto sells at a discounted price below this. All MRP values in Zepto's data are in paise (1 rupee = 100 paise), so the dashboard divides by 100 to show ₹.

**OOS** (Out of Stock) — A product marked as unavailable. If an item is OOS, it can't be sold. High OOS rates in a category usually mean lost revenue.

**ABC Analysis** — A way to rank products by importance. Products are split into three groups:
- **Class A** — top 70% of revenue. Small number of products, but they bring in the most money. These need the most inventory attention.
- **Class B** — next 20% of revenue. Important but not critical.
- **Class C** — bottom 10% of revenue. Many products, but each brings in very little. Over-ordering these ties up cash unnecessarily.

**Safety Stock** — Extra inventory kept on hand as a buffer. If demand suddenly spikes or a delivery is delayed, safety stock keeps you from running out. Calculated based on how unpredictable demand is for that product.

**Reorder Point** — The stock level at which you should place a new order. If stock drops below this number, the product will likely run out before the next delivery arrives. Formula: `(average daily demand × lead time) + safety stock`.

**Lead Time** — How many days it takes from placing an order to receiving the stock. Shorter lead time = you can wait longer before reordering. For quick commerce like Zepto, this is typically 1–7 days depending on the supplier.

**Days of Supply** — How many days the current stock will last at the current rate of sales. If a product has 5 days of supply and lead time is 7 days, it will run out before the next delivery arrives — that's a stockout risk.

**Stockout Risk** — A score from 0 to 1 estimating how likely a product is to run out of stock before it gets replenished. 0 means well-stocked, 1 means already out of stock or extremely close to it.

**Demand Forecasting** — Predicting how many units of a product will be ordered in the future. This dashboard uses [Facebook Prophet](https://facebook.github.io/prophet/), a model that picks up on weekly and yearly seasonal patterns automatically.

**Simulated Demand** — Zepto's scraped data is a product catalog snapshot — it doesn't include order history. To enable forecasting, this project generates realistic daily order data for each product, derived from its price, discount level, and category. Cheaper products get ordered more, higher discounts drive more volume, and weekends see higher demand.

---

## Data

**Product catalog** — Real data scraped from Zepto's app. 3,732 products across 14 categories with MRP, selling price, discount %, stock quantity, weight, and OOS status.

Source: [Odongi-s-data-science-projects/Zepto-dataset-SQL](https://github.com/Odongi-s-data-science-projects/Zepto-dataset-SQL)

**Demand time-series** — Synthetically generated. 2 years (2023–2024) of daily order records per product, totalling ~2.2 million rows. Generated by `scripts/preprocess.py` on first run.

---

## Running locally

**Prerequisites:** Python 3.10+

```bash
# Clone the repo
git clone https://github.com/Bishal-NITS-2003/sales-insights.git
cd sales-insights

# Install dependencies
pip install -r requirements.txt

# Download the Zepto product catalog
python scripts/download_data.py

# Generate demand data and compute all KPIs (~2 minutes)
python scripts/preprocess.py

# Launch the dashboard
streamlit run app/dashboard.py
```

Open `http://localhost:8501` in your browser.

> The first time `preprocess.py` runs, it generates 2 years of synthetic demand data and trains Prophet models for all 14 categories. This takes about 2 minutes. After that, everything loads instantly.

---

## Project structure

```
sales-insights/
├── app/
│   └── dashboard.py        # Streamlit dashboard (6 pages)
├── scripts/
│   ├── download_data.py    # Downloads Zepto product catalog from GitHub
│   └── preprocess.py       # Builds demand data, computes KPIs, trains forecasts
├── data/                   # Pre-computed CSVs (committed except zepto_timeseries.csv)
├── requirements.txt
├── packages.txt
└── .streamlit/
    └── config.toml         # Dark theme config
```

---

## Stack

- [Streamlit](https://streamlit.io) — dashboard framework
- [Prophet](https://facebook.github.io/prophet/) — demand forecasting
- [Plotly](https://plotly.com/python/) — charts
- [Pandas](https://pandas.pydata.org) — data processing
- [SciPy](https://scipy.org) — safety stock calculation (normal distribution)
