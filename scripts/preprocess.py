# preprocess.py
# Loads the real Zepto product catalog, generates realistic synthetic time-series
# demand data derived from actual product attributes, then computes all KPIs,
# ABC classification, inventory metrics, and Prophet demand forecasts.
# Run: python scripts/preprocess.py

import os
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from datetime import datetime, timedelta

warnings.filterwarnings("ignore")

SCRIPT_DIR = os.path.dirname(__file__)
DATA_DIR   = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "data"))
RAW_CSV    = os.path.join(DATA_DIR, "zepto_products.csv")

# ── 0. Load Real Zepto Product Catalog ─────────────────────────────────────────
print("Loading Zepto product catalog ...")
raw = pd.read_csv(RAW_CSV, encoding="utf-8-sig")
raw.columns = [c.strip() for c in raw.columns]

# Clean fields
raw["name"]    = raw["name"].str.strip()
raw["Category"]= raw["Category"].str.strip()
raw["mrp_rs"]  = raw["mrp"] / 100                          # paise → ₹
raw["sell_rs"]  = raw["discountedSellingPrice"] / 100
raw["discount"] = pd.to_numeric(raw["discountPercent"], errors="coerce").fillna(0)
raw["qty_avail"]= pd.to_numeric(raw["availableQuantity"], errors="coerce").fillna(0)
raw["weight_g"] = pd.to_numeric(raw["weightInGms"],       errors="coerce").fillna(0)
raw["oos"]      = raw["outOfStock"].astype(str).str.upper().str.strip() == "TRUE"
raw["sku_id"]   = range(1, len(raw) + 1)

print(f"  Products: {len(raw)}   Categories: {raw['Category'].nunique()}")
print(f"  Categories: {sorted(raw['Category'].unique())}")

# ── 1. Generate Synthetic Time-Series Demand ───────────────────────────────────
# Strategy: derive realistic daily order counts for each SKU based on:
#   - Category base demand (groceries ordered more than electronics)
#   - Price sensitivity (cheaper items ordered more)
#   - Discount pull (higher discount → more orders)
#   - Seasonality: weekly + yearly sine waves
#   - OOS items get zero demand on their OOS days
#   Date range: 2 full years of daily data

print("\nGenerating synthetic time-series demand data ...")
np.random.seed(42)

# REDUCED TO 1 YEAR TO FIX STREAMLIT CLOUD MEMORY LIMIT
START_DATE = datetime(2023, 7, 1)
END_DATE   = datetime(2024, 6, 30)
dates = pd.date_range(START_DATE, END_DATE, freq="D")
N_DAYS = len(dates)

# Category base demand multipliers (units/day median per SKU in category)
CATEGORY_BASE = {
    "Fruits & Vegetables":   12,
    "Dairy & Breakfast":     18,
    "Snacks & Munchies":     10,
    "Beverages":              8,
    "Bakery & Biscuits":      9,
    "Cleaning & Household":   6,
    "Personal Care":          5,
    "Baby Care":              4,
    "Meat & Fish":           11,
    "Eggs":                  14,
    "Paan Corner":            3,
    "Breakfast & Instant Food": 7,
    "Masala, Oil & More":     8,
    "Dry Fruits":             5,
    "Frozen Food":            6,
    "Atta, Rice & Dal":      10,
    "Ice Creams & Desserts":  7,
    "Cold Drinks & Juices":  12,
    "Tea, Coffee & More":     8,
    "Pet Care":               3,
    "Stationery":             2,
}
DEFAULT_BASE = 6

records = []
sku_sample = raw.copy()

for _, sku in sku_sample.iterrows():
    base = CATEGORY_BASE.get(sku["Category"], DEFAULT_BASE)

    # Price elasticity: cheaper → more units sold (log-inverse)
    price_factor = max(0.3, 1.5 - np.log1p(sku["sell_rs"] / 50) * 0.3)

    # Discount pull: every 5% discount adds ~8% demand
    discount_factor = 1 + (sku["discount"] / 100) * 1.6

    # Combined base
    mu = base * price_factor * discount_factor

    for day_idx, date in enumerate(dates):
        # Weekly seasonality: weekends +20%
        dow_factor = 1.2 if date.weekday() >= 5 else 1.0

        # Yearly seasonality: summer dip for hot items, peak in Oct-Dec
        year_wave = 1 + 0.15 * np.sin(2 * np.pi * (date.timetuple().tm_yday / 365 - 0.3))

        # OOS: ~15% of days items are OOS (random)
        oos_today = sku["oos"] or (np.random.rand() < 0.08)

        if oos_today:
            orders = 0
        else:
            lam = max(0.1, mu * dow_factor * year_wave)
            orders = int(np.random.poisson(lam))

        if orders > 0:
            revenue  = orders * sku["sell_rs"]
            discount_amt = orders * (sku["mrp_rs"] - sku["sell_rs"])
            records.append({
                "date":       date,
                "sku_id":     sku["sku_id"],
                "name":       sku["name"],
                "category":   sku["Category"],
                "orders":     orders,
                "revenue":    round(revenue, 2),
                "mrp_total":  round(orders * sku["mrp_rs"], 2),
                "discount_rs":round(discount_amt, 2),
                "sell_price": sku["sell_rs"],
                "mrp_price":  sku["mrp_rs"],
                "discount_pct": sku["discount"],
                "weight_g":   sku["weight_g"],
            })

ts = pd.DataFrame(records)
ts.to_csv(os.path.join(DATA_DIR, "zepto_timeseries.csv"), index=False)
print(f"  Generated {len(ts):,} daily order records across {N_DAYS} days")

# ── 2. Supply-Chain KPIs ────────────────────────────────────────────────────────
print("\nComputing supply-chain KPIs ...")

total_skus     = len(raw)
oos_rate       = raw["oos"].mean() * 100
avg_discount   = raw["discount"].mean()
avg_mrp        = raw["mrp_rs"].mean()
avg_sell       = raw["sell_rs"].mean()
rev_potential  = (raw["mrp_rs"] * raw["qty_avail"]).sum()
total_revenue  = ts["revenue"].sum()
total_orders   = ts["orders"].sum()
total_discount = ts["discount_rs"].sum()

sc_kpis = pd.DataFrame([
    {"metric": "Total SKUs",              "value": f"{total_skus:,}"},
    {"metric": "Product Categories",      "value": str(raw["Category"].nunique())},
    {"metric": "Out-of-Stock Rate (%)",   "value": f"{oos_rate:.1f}%"},
    {"metric": "Avg Discount (%)",        "value": f"{avg_discount:.1f}%"},
    {"metric": "Avg MRP (₹)",             "value": f"₹{avg_mrp:.0f}"},
    {"metric": "Avg Selling Price (₹)",   "value": f"₹{avg_sell:.0f}"},
    {"metric": "Revenue Potential (₹)",   "value": f"₹{rev_potential:,.0f}"},
    {"metric": "Simulated Revenue (₹)",   "value": f"₹{total_revenue:,.0f}"},
    {"metric": "Simulated Orders",        "value": f"{total_orders:,}"},
    {"metric": "Discount Given (₹)",      "value": f"₹{total_discount:,.0f}"},
])
sc_kpis.to_csv(os.path.join(DATA_DIR, "supply_chain_kpis.csv"), index=False)
print(f"  Saved supply_chain_kpis.csv")

# ── 3. Weekly GMV ───────────────────────────────────────────────────────────────
ts["week"] = pd.to_datetime(ts["date"]).dt.to_period("W").astype(str)
weekly_gmv = ts.groupby("week").agg(
    gmv=("revenue", "sum"),
    orders=("orders", "sum"),
).reset_index()
weekly_gmv.to_csv(os.path.join(DATA_DIR, "weekly_gmv.csv"), index=False)
print(f"  Saved weekly_gmv.csv ({len(weekly_gmv)} weeks)")

# ── 4. Category Summary ─────────────────────────────────────────────────────────
print("Computing category summary ...")
cat_ts = ts.groupby("category").agg(
    revenue=("revenue", "sum"),
    orders=("orders", "sum"),
    discount_rs=("discount_rs", "sum"),
).reset_index()

cat_prod = raw.groupby("Category").agg(
    sku_count=("sku_id", "count"),
    oos_count=("oos", "sum"),
    avg_mrp=("mrp_rs", "mean"),
    avg_discount=("discount", "mean"),
    rev_potential=("mrp_rs", lambda x: (x * raw.loc[x.index, "qty_avail"]).sum()),
).reset_index().rename(columns={"Category": "category"})

cat_summary = cat_ts.merge(cat_prod, on="category", how="outer")
cat_summary["oos_rate"] = (cat_summary["oos_count"] / cat_summary["sku_count"] * 100).fillna(0)
cat_summary.to_csv(os.path.join(DATA_DIR, "category_summary.csv"), index=False)
print(f"  Saved category_summary.csv ({len(cat_summary)} categories)")

# ── 5. SKU-Level KPIs + ABC Analysis ───────────────────────────────────────────
print("Computing SKU KPIs + ABC classification ...")
sku_ts = ts.groupby(["sku_id", "name", "category"]).agg(
    total_revenue=("revenue", "sum"),
    total_orders=("orders",   "sum"),
    total_discount=("discount_rs","sum"),
    avg_sell_price=("sell_price","mean"),
).reset_index()

sku_meta = raw[["sku_id","name","Category","mrp_rs","sell_rs","discount",
                "qty_avail","weight_g","oos"]].rename(
    columns={"Category":"category","mrp_rs":"mrp","sell_rs":"sell_price_catalog",
             "discount":"discount_pct","qty_avail":"stock_on_hand",
             "oos":"out_of_stock"})

sku = sku_ts.merge(sku_meta, on=["sku_id","name","category"], how="left")

# ABC by total revenue
sku = sku.sort_values("total_revenue", ascending=False).reset_index(drop=True)
total_rev = sku["total_revenue"].sum()
sku["cumrev_pct"] = sku["total_revenue"].cumsum() / total_rev * 100
sku["abc_class"] = sku["cumrev_pct"].apply(
    lambda p: "A" if p <= 70 else ("B" if p <= 90 else "C")
)

# Inventory metrics
weekly_sku = ts.groupby(["sku_id","week"])["orders"].sum().reset_index()
sku_stats  = weekly_sku.groupby("sku_id")["orders"].agg(
    avg_weekly_demand="mean", std_weekly_demand="std"
).reset_index().fillna(0)
sku = sku.merge(sku_stats, on="sku_id", how="left")
sku["avg_weekly_demand"]  = sku["avg_weekly_demand"].fillna(0)
sku["std_weekly_demand"]  = sku["std_weekly_demand"].fillna(0)

np.random.seed(7)
lead_map = {"A": (1, 2), "B": (2, 4), "C": (3, 7)}
sku["lead_time_days"] = sku["abc_class"].map(
    lambda c: int(np.random.uniform(*lead_map.get(c, (2, 5))))
)
Z = stats.norm.ppf(0.95)
sku["safety_stock"]  = (
    Z * sku["std_weekly_demand"] * np.sqrt(sku["lead_time_days"] / 7)
).clip(lower=0).astype(int)
sku["reorder_point"] = (
    sku["avg_weekly_demand"] * (sku["lead_time_days"] / 7) + sku["safety_stock"]
).clip(lower=0).astype(int)
sku["reorder_qty"] = (
    sku["avg_weekly_demand"] * sku["lead_time_days"] / 7 * 2
).clip(lower=1).astype(int)
sku["days_of_supply"] = np.where(
    sku["avg_weekly_demand"] > 0,
    (sku["stock_on_hand"] / (sku["avg_weekly_demand"] / 7)).clip(upper=365),
    999
).astype(int)
sku["stockout_risk"] = (
    1 - (sku["days_of_supply"] / (sku["lead_time_days"] + 1)).clip(0, 1)
).round(3)
sku.loc[sku["out_of_stock"] == True, "stockout_risk"] = 1.0

sku.to_csv(os.path.join(DATA_DIR, "sku_kpis.csv"), index=False)
print(f"  Saved sku_kpis.csv ({len(sku)} SKUs)  "
      f"A:{(sku['abc_class']=='A').sum()} B:{(sku['abc_class']=='B').sum()} C:{(sku['abc_class']=='C').sum()}")

# ── 6. Discount Analysis ─────────────────────────────────────────────────────────
print("Computing discount band analysis ...")
raw["discount_band"] = pd.cut(
    raw["discount"],
    bins=[0, 10, 20, 30, 40, 50, 100],
    labels=["0-10%","10-20%","20-30%","30-40%","40-50%","50%+"],
    right=True
)
disc_summary = raw.groupby("discount_band", observed=True).agg(
    sku_count=("sku_id",   "count"),
    avg_mrp=("mrp_rs",     "mean"),
    avg_sell=("sell_rs",   "mean"),
    oos_count=("oos",      "sum"),
).reset_index()
disc_summary.to_csv(os.path.join(DATA_DIR, "discount_analysis.csv"), index=False)
print(f"  Saved discount_analysis.csv")

# ── 7. Prophet Demand Forecasts by Category ─────────────────────────────────────
print("\nRunning Prophet demand forecasts by category ...")
try:
    from prophet import Prophet
    forecast_frames = []

    for cat in ts["category"].unique():
        cat_df = (ts[ts["category"] == cat]
                    .groupby("date")["orders"]
                    .sum()
                    .reset_index()
                    .rename(columns={"date":"ds","orders":"y"}))
        cat_df["ds"] = pd.to_datetime(cat_df["ds"])

        if len(cat_df) < 60:
            print(f"    {cat}: skipped (too few rows)")
            continue
        try:
            m = Prophet(
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.1,
                seasonality_mode="multiplicative",
                interval_width=0.90,
            )
            m.fit(cat_df)
            future = m.make_future_dataframe(periods=56)
            fcast  = m.predict(future)
            fcast["category"] = cat
            fcast["yhat"]       = fcast["yhat"].clip(lower=0)
            fcast["yhat_lower"] = fcast["yhat_lower"].clip(lower=0)
            forecast_frames.append(
                fcast[["ds","category","yhat","yhat_lower","yhat_upper"]]
            )
            print(f"    {cat}: OK")
        except Exception as e:
            print(f"    {cat}: FAILED ({e})")

    if forecast_frames:
        forecasts = pd.concat(forecast_frames, ignore_index=True)
        forecasts.to_csv(os.path.join(DATA_DIR, "sku_forecasts.csv"), index=False)
        print(f"  Saved sku_forecasts.csv ({len(forecasts):,} rows)")
    else:
        print("  No forecasts generated.")

except ImportError:
    print("  Prophet not installed. Run: pip install prophet")

print("\nDone! All files saved to data/")
print("Run:  streamlit run app/dashboard.py")
