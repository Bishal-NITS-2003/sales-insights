# dashboard.py — Zepto Supply Chain & Product Analytics Dashboard
# Real Zepto product catalog + synthetic demand time-series
# Run: streamlit run app/dashboard.py

import os
import sys
import subprocess
import warnings
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

warnings.filterwarnings("ignore")

# ── Auto-bootstrap on cloud: run preprocess if data is missing ──────────────────
APP_DIR  = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(APP_DIR, "..", "data"))
SCRIPTS  = os.path.normpath(os.path.join(APP_DIR, "..", "scripts"))

_needs_setup = not os.path.exists(os.path.join(DATA_DIR, "sku_kpis.csv"))
if _needs_setup:
    # Show a placeholder page while we build the data
    st.set_page_config(page_title="Zepto Analytics — Setting up...", page_icon="⚡", layout="centered")
    st.markdown("## ⚡ Zepto Analytics")
    st.markdown("**First-time setup in progress** — downloading product data and computing KPIs. "
                "This takes ~2 minutes and only happens once.")
    prog = st.progress(0, text="Downloading Zepto product catalog...")
    try:
        subprocess.run([sys.executable, os.path.join(SCRIPTS, "download_data.py")],
                       check=True, capture_output=True)
        prog.progress(25, text="Running preprocessing & generating demand data...")
        subprocess.run([sys.executable, os.path.join(SCRIPTS, "preprocess.py")],
                       check=True, capture_output=True)
        prog.progress(100, text="Done! Reloading dashboard...")
        st.success("Setup complete! The page will reload automatically.")
        st.rerun()
    except Exception as e:
        st.error(f"Setup failed: {e}\n\nRun locally: `python scripts/download_data.py && python scripts/preprocess.py`")
        st.stop()


st.set_page_config(
    page_title="Zepto Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_DIR  = os.path.dirname(__file__)
DATA_DIR = os.path.normpath(os.path.join(APP_DIR, "..", "data"))

# ── CSS ─────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp {
    background: linear-gradient(135deg, #0a0a14 0%, #0c1220 50%, #080f1a 100%);
    min-height: 100vh;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f1117 0%, #0a0c12 100%) !important;
    border-right: 1px solid rgba(255,255,255,0.06);
}

/* KPI cards */
.metric-card {
    background: linear-gradient(135deg,rgba(255,255,255,0.06) 0%,rgba(255,255,255,0.02) 100%);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 16px;
    padding: 18px 20px;
    text-align: center;
    backdrop-filter: blur(10px);
    transition: transform .2s, box-shadow .2s;
    position: relative; overflow: hidden;
}
.metric-card::before {
    content:''; position:absolute; top:0;left:0;right:0;height:3px;
    background: var(--accent, linear-gradient(90deg,#7c3aed,#a855f7));
    border-radius:16px 16px 0 0;
}
.metric-card:hover { transform:translateY(-2px); box-shadow:0 8px 32px rgba(124,58,237,.2); }
.metric-label { font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:1.2px;
    color:rgba(255,255,255,.4);margin-bottom:8px; }
.metric-value { font-size:26px;font-weight:800;color:#fff;line-height:1;margin-bottom:3px; }
.metric-sub   { font-size:11px;color:rgba(255,255,255,.35); }

/* Section header */
.section-header { font-size:18px;font-weight:700;color:#e2e8f0;margin:20px 0 8px;
    display:flex;align-items:center;gap:8px; }

/* Guide / tip boxes */
.guide-box {
    background:rgba(124,58,237,.08);border:1px solid rgba(124,58,237,.2);
    border-left:4px solid #7c3aed;border-radius:10px;padding:12px 18px;
    margin-bottom:18px;font-size:13px;color:#c4b5fd;line-height:1.6;
}
.tip-box {
    background:rgba(16,185,129,.06);border:1px solid rgba(16,185,129,.18);
    border-left:4px solid #10b981;border-radius:10px;padding:9px 15px;
    margin:6px 0 16px;font-size:12px;color:#6ee7b7;line-height:1.55;
}

/* Recommendation cards */
.rec-card {
    background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);
    border-left:4px solid var(--bc,#7c3aed);border-radius:12px;
    padding:14px 18px;margin-bottom:10px;font-size:13px;color:#cbd5e1;line-height:1.6;
}
.rec-card strong { color:#f1f5f9; }

#MainMenu, footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

# ── Data Loader ──────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_all():
    def read(fname):
        p = os.path.join(DATA_DIR, fname)
        return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()

    raw    = read("zepto_products.csv")
    kpis   = read("supply_chain_kpis.csv")
    weekly = read("weekly_gmv.csv")
    sku    = read("sku_kpis.csv")
    fcast  = read("sku_forecasts.csv")
    cat    = read("category_summary.csv")
    disc   = read("discount_analysis.csv")
    ts     = read("zepto_timeseries.csv")

    if not raw.empty:
        raw.columns = [c.strip() for c in raw.columns]
        raw["name"]     = raw["name"].str.strip()
        raw["Category"] = raw["Category"].str.strip()
        raw["mrp_rs"]   = raw["mrp"] / 100
        raw["sell_rs"]  = raw["discountedSellingPrice"] / 100
        raw["discount"] = pd.to_numeric(raw["discountPercent"], errors="coerce").fillna(0)
        raw["qty_avail"]= pd.to_numeric(raw["availableQuantity"], errors="coerce").fillna(0)
        raw["oos"]      = raw["outOfStock"].astype(str).str.upper().str.strip() == "TRUE"
        raw["sku_id"]   = range(1, len(raw)+1)

    if not ts.empty:
        ts["date"] = pd.to_datetime(ts["date"], errors="coerce")

    return raw, kpis, weekly, sku, fcast, cat, disc, ts

# ── Sidebar ──────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:14px 0 22px;'>
        <div style='font-size:34px;'>⚡</div>
        <div style='font-size:16px;font-weight:800;color:#f1f5f9;letter-spacing:.5px;'>Zepto Analytics</div>
        <div style='font-size:10px;color:#7c3aed;font-weight:600;letter-spacing:1px;text-transform:uppercase;'>
            Supply Chain Intelligence</div>
    </div>""", unsafe_allow_html=True)

    page = st.radio("Nav", [
        "📊  Overview",
        "📈  Demand Forecasting",
        "💰  Pricing & Discounts",
        "🏭  Inventory Planning",
        "🔤  ABC Analysis",
        "💡  Recommendations",
    ], label_visibility="collapsed")

    page_desc = {
        "Overview":      "High-level KPIs across all Zepto product categories — revenue, orders, discounts, and OOS rate.",
        "Forecasting":   "2-year simulated demand history with 8-week Prophet forecast per category.",
        "Pricing":       "Discount distribution, MRP vs selling price by category, and price-band breakdown.",
        "Inventory":     "Stockout risk heatmap, safety stock, reorder points, and SKU-level inventory table.",
        "ABC":           "Pareto revenue classification of SKUs into critical (A), important (B), and low-value (C) tiers.",
        "Recommendations":"Auto-generated insights: OOS alerts, discount optimization, and restock priorities.",
    }
    active = [k for k in page_desc if k in page]
    if active:
        st.markdown(f"<div style='font-size:12px;color:rgba(255,255,255,.4);padding:10px 6px 0;'>"
                    f"{page_desc[active[0]]}</div>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<div style='font-size:10px;color:rgba(255,255,255,.25);text-align:center;'>"
                "Source: Zepto scraped product catalog<br>Synthetic demand · 2023–2024</div>",
                unsafe_allow_html=True)

# ── Load ─────────────────────────────────────────────────────────────────────────
with st.spinner("Loading Zepto analytics..."):
    raw, kpis_df, weekly_gmv, sku_kpis, fcast, cat_sum, disc_df, ts = load_all()

if raw.empty:
    st.error("❌ Dataset not found. Run: `python scripts/download_data.py` then `python scripts/preprocess.py`")
    st.stop()
if sku_kpis.empty:
    st.warning("⚠️ Pre-computed files missing. Run `python scripts/preprocess.py`.")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 1 — OVERVIEW
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if "Overview" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        Zepto Supply Chain Overview</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        Real product catalog · Synthetic demand simulation · 2023–2024</p>""",
        unsafe_allow_html=True)

    st.markdown("<div class='guide-box'>A high-level snapshot of Zepto's product portfolio performance — "
                "covering SKU counts, revenue, discounts, and out-of-stock exposure across all categories.</div>",
                unsafe_allow_html=True)

    # KPI cards
    total_skus  = len(raw)
    oos_rate    = raw["oos"].mean() * 100
    avg_disc    = raw["discount"].mean()
    avg_mrp     = raw["mrp_rs"].mean()
    total_rev   = ts["revenue"].sum() if not ts.empty else 0
    total_disc  = ts["discount_rs"].sum() if not ts.empty else 0

    kpi_data = [
        ("Total SKUs",       f"{total_skus:,}",       "#7c3aed"),
        ("Categories",       f"{raw['Category'].nunique()}", "#a855f7"),
        ("OOS Rate",         f"{oos_rate:.1f}%",      "#f43f5e"),
        ("Avg Discount",     f"{avg_disc:.1f}%",      "#f59e0b"),
        ("Avg MRP",          f"₹{avg_mrp:.0f}",       "#06b6d4"),
        ("Sim. Revenue",     f"₹{total_rev/1e7:.1f}Cr", "#10b981"),
    ]
    cols = st.columns(6)
    for col, (lbl, val, clr) in zip(cols, kpi_data):
        with col:
            st.markdown(f"""<div class="metric-card" style="--accent:linear-gradient(90deg,{clr},{clr}99);">
                <div class="metric-label">{lbl}</div>
                <div class="metric-value">{val}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Weekly GMV trend + Category donut
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("<div class='section-header'>📈 Weekly Revenue Trend</div>", unsafe_allow_html=True)
        st.markdown("<div class='tip-box'>Simulated weekly revenue over 2 years, derived from real Zepto prices and category demand patterns.</div>",
                    unsafe_allow_html=True)
        if not weekly_gmv.empty:
            weekly_gmv["week_dt"] = pd.to_datetime(weekly_gmv["week"].str[:10], errors="coerce")
            weekly_gmv = weekly_gmv.dropna(subset=["week_dt"]).sort_values("week_dt")
            fig = go.Figure(go.Scatter(
                x=weekly_gmv["week_dt"], y=weekly_gmv["gmv"],
                fill="tozeroy", line=dict(color="#7c3aed", width=2.5),
                fillcolor="rgba(124,58,237,0.12)",
                hovertemplate="Week: %{x|%b %d, %Y}<br>Revenue: ₹%{y:,.0f}<extra></extra>",
            ))
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#94a3b8", size=12),
                margin=dict(l=0,r=0,t=10,b=0), height=280,
                xaxis=dict(showgrid=False), hovermode="x unified",
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickprefix="₹", tickformat=",.0f"))
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("<div class='section-header'>🗂️ Revenue by Category</div>", unsafe_allow_html=True)
        if not cat_sum.empty:
            palette = ["#7c3aed","#a855f7","#06b6d4","#10b981","#f59e0b",
                       "#f43f5e","#ec4899","#3b82f6","#84cc16","#f97316",
                       "#14b8a6","#6366f1","#e11d48","#0ea5e9","#d97706"]
            top_cats = cat_sum.nlargest(10, "revenue")
            fig2 = go.Figure(go.Pie(
                labels=top_cats["category"], values=top_cats["revenue"],
                hole=0.55, textinfo="percent", textfont_size=11,
                marker=dict(colors=palette[:len(top_cats)], line=dict(color="#0a0a14", width=2)),
            ))
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", showlegend=True,
                legend=dict(font=dict(color="#94a3b8", size=10), bgcolor="rgba(0,0,0,0)"),
                margin=dict(l=0,r=0,t=10,b=0), height=280)
            st.plotly_chart(fig2, use_container_width=True)

    # OOS by category bar
    st.markdown("<div class='section-header'>🚨 Out-of-Stock Rate by Category</div>", unsafe_allow_html=True)
    st.markdown("<div class='tip-box'>Categories with high OOS rates represent lost revenue — these need urgent restocking attention.</div>",
                unsafe_allow_html=True)
    if not cat_sum.empty:
        oos_data = cat_sum[["category","oos_rate"]].sort_values("oos_rate", ascending=True)
        bar_colors = ["#f43f5e" if r > 30 else "#f59e0b" if r > 15 else "#10b981"
                      for r in oos_data["oos_rate"]]
        fig3 = go.Figure(go.Bar(
            x=oos_data["oos_rate"], y=oos_data["category"],
            orientation="h", marker_color=bar_colors,
            text=oos_data["oos_rate"].map(lambda x: f"{x:.0f}%"),
            textposition="outside", textfont=dict(color="#94a3b8", size=11),
        ))
        fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#94a3b8", size=11),
            margin=dict(l=0,r=60,t=10,b=0), height=max(250, len(oos_data)*28),
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)", ticksuffix="%"),
            yaxis=dict(showgrid=False))
        st.plotly_chart(fig3, use_container_width=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 2 — DEMAND FORECASTING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif "Forecasting" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        Demand Forecasting</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        Category-level demand forecast using Facebook Prophet — trained on 2 years of simulated order history.</p>""",
        unsafe_allow_html=True)
    st.markdown("<div class='guide-box'>Daily order volumes are simulated from real Zepto pricing, "
                "discount levels, and category demand profiles. Prophet models weekly and yearly "
                "seasonality to forecast the next 4–8 weeks.</div>", unsafe_allow_html=True)

    if ts.empty:
        st.error("Run `python scripts/preprocess.py` first."); st.stop()

    categories = sorted(ts["category"].unique())
    col1, col2 = st.columns([2, 1])
    with col1:
        sel_cat = st.selectbox("Category", categories,
                               help="Product category to forecast")
    with col2:
        horizon = st.selectbox("Forecast Horizon", ["4 weeks", "8 weeks"],
                               help="How far ahead to predict")
    horizon_days = 28 if "4" in horizon else 56

    # Historical
    hist = (ts[ts["category"] == sel_cat]
              .groupby("date")["orders"].sum()
              .reset_index().rename(columns={"date":"ds","orders":"y"})
              .sort_values("ds"))

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hist["ds"].tail(180), y=hist["y"].tail(180),
        name="Historical", mode="lines",
        line=dict(color="#7c3aed", width=2),
        hovertemplate="%{x|%b %d}<br>Orders: %{y:,.0f}<extra>Actual</extra>",
    ))

    if not fcast.empty and "category" in fcast.columns:
        fcast["ds"] = pd.to_datetime(fcast["ds"], errors="coerce")
        cf = fcast[fcast["category"] == sel_cat].copy()
        future_f = cf[cf["ds"] > hist["ds"].max()].head(horizon_days)

        if not future_f.empty:
            # CI band
            fig.add_trace(go.Scatter(
                x=pd.concat([future_f["ds"], future_f["ds"].iloc[::-1]]),
                y=pd.concat([future_f["yhat_upper"], future_f["yhat_lower"].iloc[::-1]]),
                fill="toself", fillcolor="rgba(168,85,247,0.12)",
                line=dict(color="rgba(0,0,0,0)"), showlegend=False, name="90% CI",
            ))
            fig.add_trace(go.Scatter(
                x=future_f["ds"], y=future_f["yhat"],
                name="Forecast", mode="lines",
                line=dict(color="#a855f7", width=2.5, dash="dash"),
                hovertemplate="%{x|%b %d}<br>Forecast: %{y:,.0f}<extra>Forecast</extra>",
            ))
            avg_hist  = hist["y"].tail(28).mean()
            avg_fcast = future_f["yhat"].mean()
            delta     = (avg_fcast - avg_hist) / avg_hist * 100 if avg_hist else 0
            sign      = "+" if delta >= 0 else ""
            clr_d     = "#10b981" if delta >= 0 else "#f87171"

            kc1, kc2, kc3 = st.columns(3)
            for c, (lbl, val) in zip([kc1,kc2,kc3], [
                ("Avg Daily (Last 28d)", f"{avg_hist:.0f} orders"),
                (f"Avg Daily ({horizon})", f"{avg_fcast:.0f} orders"),
                ("Demand Change", f'<span style="color:{clr_d}">{sign}{delta:.1f}%</span>'),
            ]):
                with c:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">{lbl}</div>'
                                f'<div class="metric-value" style="font-size:22px;">{val}</div></div>',
                                unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
    else:
        st.info("Run `python scripts/preprocess.py` to generate forecasts.")

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#94a3b8", size=12),
        margin=dict(l=0,r=0,t=30,b=0), height=400,
        legend=dict(font=dict(color="#94a3b8"), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(showgrid=False, title="Date"),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", title="Orders/Day"),
        hovermode="x unified",
        title=dict(text=f"{sel_cat} — Demand Forecast ({horizon})",
                   font=dict(color="#e2e8f0", size=15)),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Monthly bar
    st.markdown("<div class='section-header'>📅 Monthly Order Volume</div>", unsafe_allow_html=True)
    st.markdown("<div class='tip-box'>Monthly order volumes for the selected category — reveals seasonal demand patterns for procurement planning.</div>",
                unsafe_allow_html=True)
    hist["month"] = hist["ds"].dt.to_period("M").astype(str)
    monthly = hist.groupby("month")["y"].sum().reset_index()
    fig_m = go.Figure(go.Bar(x=monthly["month"], y=monthly["y"], marker_color="#7c3aed",
        text=monthly["y"].apply(lambda x: f"{x:,.0f}"), textposition="outside",
        textfont=dict(color="#94a3b8", size=9)))
    fig_m.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#94a3b8", size=10),
        margin=dict(l=0,r=0,t=10,b=0), height=240,
        xaxis=dict(showgrid=False, tickfont=dict(size=8)),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)"))
    st.plotly_chart(fig_m, use_container_width=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 3 — PRICING & DISCOUNTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif "Pricing" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        Pricing & Discounts</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        MRP vs selling price, discount distribution, and price-band analysis across all Zepto SKUs.</p>""",
        unsafe_allow_html=True)
    st.markdown("<div class='guide-box'>Analysis of Zepto's real pricing and discount strategy — "
                "showing which categories offer the deepest discounts and how price bands are distributed across the catalog.</div>",
                unsafe_allow_html=True)

    # Summary KPIs
    k1, k2, k3, k4 = st.columns(4)
    high_disc_skus = (raw["discount"] >= 30).sum()
    oos_skus       = raw["oos"].sum()
    max_disc_sku   = raw.loc[raw["discount"].idxmax(), "name"] if len(raw) > 0 else "-"
    max_disc_val   = raw["discount"].max()
    savings_total  = (raw["mrp_rs"] - raw["sell_rs"]).clip(lower=0).sum()

    for col, (lbl, val, clr) in zip([k1,k2,k3,k4], [
        ("SKUs ≥30% Discount", str(high_disc_skus),  "#7c3aed"),
        ("OOS SKUs",           str(int(oos_skus)),   "#f43f5e"),
        ("Max Discount",       f"{max_disc_val:.0f}%","#f59e0b"),
        ("Total Savings Pool", f"₹{savings_total:,.0f}","#10b981"),
    ]):
        with col:
            st.markdown(f'<div class="metric-card" style="--accent:linear-gradient(90deg,{clr},{clr}99);">'
                        f'<div class="metric-label">{lbl}</div>'
                        f'<div class="metric-value" style="font-size:22px;">{val}</div></div>',
                        unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    p1, p2 = st.columns(2)
    with p1:
        # Discount distribution histogram
        st.markdown("<div class='section-header'>📊 Discount Distribution</div>", unsafe_allow_html=True)
        st.markdown("<div class='tip-box'>Distribution of discount percentages across all Zepto SKUs — shows how aggressively each product is priced.</div>",
                    unsafe_allow_html=True)
        fig_hist = go.Figure(go.Histogram(
            x=raw["discount"], nbinsx=25,
            marker_color="#7c3aed", opacity=0.85,
            hovertemplate="Discount: %{x:.0f}%<br>SKUs: %{y}<extra></extra>",
        ))
        fig_hist.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#94a3b8", size=11),
            margin=dict(l=0,r=0,t=10,b=0), height=280,
            xaxis=dict(title="Discount %", showgrid=False),
            yaxis=dict(title="# SKUs", showgrid=True, gridcolor="rgba(255,255,255,.05)"))
        st.plotly_chart(fig_hist, use_container_width=True)

    with p2:
        # MRP vs Selling Price by category scatter
        st.markdown("<div class='section-header'>💹 Avg MRP vs Selling Price by Category</div>", unsafe_allow_html=True)
        st.markdown("<div class='tip-box'>Gap between MRP and selling price reveals the discount depth in each category.</div>",
                    unsafe_allow_html=True)
        cat_price = raw.groupby("Category").agg(
            avg_mrp=("mrp_rs","mean"), avg_sell=("sell_rs","mean")
        ).reset_index().nlargest(15, "avg_mrp")
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(name="Avg MRP", x=cat_price["Category"], y=cat_price["avg_mrp"],
            marker_color="#7c3aed", opacity=0.9))
        fig_bar.add_trace(go.Bar(name="Avg Selling Price", x=cat_price["Category"], y=cat_price["avg_sell"],
            marker_color="#a855f7", opacity=0.9))
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            barmode="group", font=dict(family="Inter", color="#94a3b8", size=10),
            margin=dict(l=0,r=0,t=10,b=0), height=280,
            xaxis=dict(showgrid=False, tickangle=-35, tickfont=dict(size=9)),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)", tickprefix="₹"),
            legend=dict(font=dict(color="#94a3b8", size=11), bgcolor="rgba(0,0,0,0)"))
        st.plotly_chart(fig_bar, use_container_width=True)

    # Discount band breakdown
    st.markdown("<div class='section-header'>🏷️ SKU Count by Discount Band</div>", unsafe_allow_html=True)
    if not disc_df.empty:
        palette_d = ["#10b981","#06b6d4","#7c3aed","#a855f7","#f59e0b","#f43f5e"]
        fig_d = go.Figure(go.Bar(
            x=disc_df["discount_band"].astype(str), y=disc_df["sku_count"],
            marker_color=palette_d[:len(disc_df)],
            text=disc_df["sku_count"], textposition="outside",
            textfont=dict(color="#94a3b8", size=12),
            hovertemplate="Band: %{x}<br>SKUs: %{y}<extra></extra>",
        ))
        fig_d.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#94a3b8", size=11),
            margin=dict(l=0,r=0,t=10,b=0), height=260,
            xaxis=dict(title="Discount Band", showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.05)"))
        st.plotly_chart(fig_d, use_container_width=True)

    # Top discounted products table
    st.markdown("<div class='section-header'>🔥 Top 20 Most Discounted SKUs</div>", unsafe_allow_html=True)
    top_disc = raw.nlargest(20,"discount")[["Category","name","mrp_rs","sell_rs","discount","oos"]].copy()
    top_disc.columns = ["Category","Product","MRP (₹)","Price (₹)","Discount %","OOS"]
    top_disc["MRP (₹)"]    = top_disc["MRP (₹)"].map(lambda x: f"₹{x:,.0f}")
    top_disc["Price (₹)"]  = top_disc["Price (₹)"].map(lambda x: f"₹{x:,.0f}")
    top_disc["Discount %"] = top_disc["Discount %"].map(lambda x: f"{x:.0f}%")
    top_disc["OOS"]        = top_disc["OOS"].map(lambda x: "🔴 Yes" if x else "🟢 No")
    st.dataframe(top_disc, use_container_width=True, height=380)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 4 — INVENTORY PLANNING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif "Inventory" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        Inventory Planning</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        Per-SKU stockout risk, safety stock, reorder points, and days of supply.</p>""",
        unsafe_allow_html=True)
    st.markdown("<div class='guide-box'>Inventory health metrics computed from simulated demand variability "
                "and Zepto's real stock levels. Identifies SKUs at risk of stocking out before the next replenishment.</div>",
                unsafe_allow_html=True)

    if sku_kpis.empty:
        st.error("Run `python scripts/preprocess.py` first."); st.stop()

    # Filters
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        cats = ["All"] + sorted(sku_kpis["category"].unique().tolist())
        cat_f = st.selectbox("Category", cats, help="Filter to one category")
    with fc2:
        abc_f = st.multiselect("ABC Class", ["A","B","C"], default=["A","B","C"],
                               help="A=high revenue, C=low revenue")
    with fc3:
        risk_f = st.selectbox("Risk Level", ["All","High (>0.7)","Medium (0.4–0.7)","Low (<0.4)"])

    inv = sku_kpis.copy()
    if cat_f != "All": inv = inv[inv["category"] == cat_f]
    if abc_f:          inv = inv[inv["abc_class"].isin(abc_f)]
    if "High"   in risk_f: inv = inv[inv["stockout_risk"] > 0.7]
    elif "Medium" in risk_f: inv = inv[(inv["stockout_risk"]>=0.4)&(inv["stockout_risk"]<=0.7)]
    elif "Low"  in risk_f: inv = inv[inv["stockout_risk"] < 0.4]

    # Summary KPIs
    high_risk = (inv["stockout_risk"] > 0.7).sum()
    oos_now   = inv["out_of_stock"].sum() if "out_of_stock" in inv.columns else 0
    below_rp  = (inv["stock_on_hand"] < inv["reorder_point"]).sum()
    avg_dos   = inv["days_of_supply"].replace(999, np.nan).mean()

    k1,k2,k3,k4 = st.columns(4)
    for col,(lbl,val,clr) in zip([k1,k2,k3,k4],[
        ("High Risk SKUs", str(int(high_risk)), "#f43f5e"),
        ("Currently OOS",  str(int(oos_now)),  "#f87171"),
        ("Below Reorder Pt",str(int(below_rp)),"#f59e0b"),
        ("Avg Days Supply", f"{avg_dos:.0f}" if not np.isnan(avg_dos) else "N/A","#06b6d4"),
    ]):
        with col:
            st.markdown(f'<div class="metric-card" style="--accent:linear-gradient(90deg,{clr},{clr}99);">'
                        f'<div class="metric-label">{lbl}</div>'
                        f'<div class="metric-value">{val}</div></div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # Stockout risk heatmap
    st.markdown("<div class='section-header'>🌡️ Stockout Risk Heatmap</div>", unsafe_allow_html=True)
    st.markdown("<div class='tip-box'>Average stockout risk per category and ABC class. Darker red = higher probability of running out before next delivery.</div>",
                unsafe_allow_html=True)
    hm_data = (sku_kpis.groupby(["category","abc_class"])["stockout_risk"]
                .mean().reset_index()
                .pivot(index="category", columns="abc_class", values="stockout_risk"))
    fig_hm = go.Figure(go.Heatmap(
        z=hm_data.values, x=hm_data.columns.tolist(), y=hm_data.index.tolist(),
        colorscale=[[0,"#064e3b"],[0.4,"#fbbf24"],[1,"#dc2626"]],
        text=np.round(hm_data.values, 2), texttemplate="%{text}",
        textfont=dict(size=12, color="white"), showscale=True, zmin=0, zmax=1,
    ))
    fig_hm.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#94a3b8", size=11),
        margin=dict(l=0,r=0,t=10,b=0), height=max(220, len(hm_data)*22),
        xaxis=dict(title="ABC Class"), yaxis=dict(title=""))
    st.plotly_chart(fig_hm, use_container_width=True)

    # SKU table
    st.markdown("<div class='section-header'>📋 SKU Inventory Detail</div>", unsafe_allow_html=True)
    st.markdown("<div class='tip-box'>Full SKU inventory — sorted by highest stockout risk. "
                "Includes safety stock, reorder point, days of supply, and actual OOS flag from Zepto data.</div>",
                unsafe_allow_html=True)

    def risk_badge(r):
        if r >= 1.0: return "🔴 OOS"
        if r > 0.7:  return "🔴 High"
        if r > 0.4:  return "🟡 Medium"
        return "🟢 Low"

    disp_cols = ["abc_class","category","name","stock_on_hand","safety_stock",
                 "reorder_point","reorder_qty","days_of_supply","stockout_risk"]
    if "out_of_stock" in inv.columns:
        disp_cols.append("out_of_stock")

    display = inv[disp_cols].copy()
    display["days_of_supply"] = display["days_of_supply"].replace(999, "∞")
    display["risk_label"] = inv["stockout_risk"].apply(risk_badge)
    display["stockout_risk"] = inv["stockout_risk"].map(lambda x: f"{x:.2f}")
    rename = {"abc_class":"Class","category":"Category","name":"Product",
              "stock_on_hand":"Stock","safety_stock":"Safety Stock",
              "reorder_point":"Reorder Pt","reorder_qty":"Reorder Qty",
              "days_of_supply":"Days Supply","stockout_risk":"Risk Score",
              "out_of_stock":"OOS (Real)","risk_label":"Risk Level"}
    display = display.rename(columns=rename)
    display = display.sort_values("Risk Score", ascending=False)
    st.dataframe(display, use_container_width=True, height=420)

    csv_data = inv.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Reorder List (CSV)", csv_data,
                       "zepto_reorder_list.csv", "text/csv", use_container_width=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 5 — ABC ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif "ABC" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        ABC Analysis</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        Pareto classification of Zepto SKUs by simulated revenue contribution.</p>""",
        unsafe_allow_html=True)
    st.markdown("<div class='guide-box'>ABC Analysis classifies all SKUs into three tiers based on cumulative revenue. "
                "A small number of Class A products drive the majority of revenue — "
                "these deserve the most inventory attention and promotional investment.</div>",
                unsafe_allow_html=True)

    if sku_kpis.empty:
        st.error("Run `python scripts/preprocess.py` first."); st.stop()

    sku_s = sku_kpis.sort_values("total_revenue", ascending=False).reset_index(drop=True)
    tot   = sku_s["total_revenue"].sum()

    a_rev = sku_s[sku_s["abc_class"]=="A"]["total_revenue"].sum()
    b_rev = sku_s[sku_s["abc_class"]=="B"]["total_revenue"].sum()
    c_rev = sku_s[sku_s["abc_class"]=="C"]["total_revenue"].sum()

    cols3 = st.columns(3)
    for col, (title, cnt, rev, clr, desc) in zip(cols3, [
        ("A — Critical",  (sku_s["abc_class"]=="A").sum(), a_rev,"#7c3aed","Top 70% revenue"),
        ("B — Important", (sku_s["abc_class"]=="B").sum(), b_rev,"#a855f7","Next 20% revenue"),
        ("C — Low-value", (sku_s["abc_class"]=="C").sum(), c_rev,"#06b6d4","Bottom 10% revenue"),
    ]):
        with col:
            st.markdown(f'<div class="metric-card" style="--accent:linear-gradient(90deg,{clr},{clr}99);">'
                        f'<div class="metric-label">{title}</div>'
                        f'<div class="metric-value">{cnt} SKUs</div>'
                        f'<div class="metric-sub">₹{rev/1e3:.0f}K · {rev/tot*100:.1f}% rev — {desc}</div>'
                        f'</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    pa1, pa2 = st.columns([3,1])
    with pa1:
        st.markdown("<div class='section-header'>📉 Pareto Curve</div>", unsafe_allow_html=True)
        st.markdown("<div class='tip-box'>Cumulative revenue % as SKUs are added by revenue rank. Shaded zones mark Class A (70%), B (90%), and C boundaries.</div>",
                    unsafe_allow_html=True)
        top_n  = min(200, len(sku_s))
        pareto = sku_s.head(top_n).copy()
        pareto["rank"]      = range(1, top_n+1)
        pareto["cumrev_pct"]= pareto["total_revenue"].cumsum() / tot * 100
        a_cut  = int((pareto["abc_class"]=="A").sum())
        b_cut  = int(pareto["abc_class"].isin(["A","B"]).sum())

        fig_p = go.Figure()
        for x0, x1, fc_, lbl_ in [
            (0, a_cut, "rgba(124,58,237,0.12)","Class A"),
            (a_cut, b_cut, "rgba(168,85,247,0.12)","Class B"),
            (b_cut, top_n, "rgba(6,182,212,0.08)","Class C"),
        ]:
            fig_p.add_vrect(x0=x0, x1=x1, fillcolor=fc_,
                annotation_text=lbl_, annotation_position="top left",
                annotation_font_color="#94a3b8", layer="below", line_width=0)
        fig_p.add_trace(go.Scatter(x=pareto["rank"], y=pareto["cumrev_pct"],
            mode="lines", fill="tozeroy", fillcolor="rgba(124,58,237,0.07)",
            line=dict(color="#7c3aed", width=3),
            hovertemplate="Rank %{x}<br>Cumulative: %{y:.1f}%<extra></extra>"))
        fig_p.add_hline(y=70, line_dash="dot", line_color="#7c3aed",
                        annotation_text="70%", annotation_font_color="#7c3aed")
        fig_p.add_hline(y=90, line_dash="dot", line_color="#a855f7",
                        annotation_text="90%", annotation_font_color="#a855f7")
        fig_p.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter",color="#94a3b8",size=12),
            margin=dict(l=0,r=0,t=10,b=0), height=340,
            xaxis=dict(title="SKU Rank", showgrid=False),
            yaxis=dict(title="Cumulative Revenue %", showgrid=True,
                       gridcolor="rgba(255,255,255,.05)", range=[0,105]))
        st.plotly_chart(fig_p, use_container_width=True)

    with pa2:
        st.markdown("<div class='section-header'>🍩 SKU Split</div>", unsafe_allow_html=True)
        abc_c = sku_s["abc_class"].value_counts().reset_index()
        abc_c.columns = ["class","count"]
        fig_d = go.Figure(go.Pie(
            labels=abc_c["class"], values=abc_c["count"], hole=0.60,
            marker=dict(colors=["#7c3aed","#a855f7","#06b6d4"],
                        line=dict(color="#0a0a14",width=3)),
            textinfo="label+percent", textfont=dict(size=12,color="white"),
        ))
        fig_d.update_layout(paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
                            margin=dict(l=0,r=0,t=10,b=0), height=340)
        st.plotly_chart(fig_d, use_container_width=True)

    # Table
    st.markdown("<div class='section-header'>📋 ABC Classification Table</div>", unsafe_allow_html=True)
    st.markdown("<div class='tip-box'>Full SKU list with revenue, orders, and cumulative revenue share. Filter by class to drill in.</div>",
                unsafe_allow_html=True)
    abc_f2 = st.multiselect("Filter by class", ["A","B","C"], default=["A","B","C"],
                             key="abc2", help="A=critical, B=important, C=low-value")
    show_cols = ["abc_class","category","name","total_revenue","total_orders","discount_pct","cumrev_pct"]
    show = sku_s[sku_s["abc_class"].isin(abc_f2)][show_cols].copy()
    show.columns = ["Class","Category","Product","Revenue (₹)","Orders","Discount %","Cum Rev %"]
    show["Revenue (₹)"] = show["Revenue (₹)"].map(lambda x: f"₹{x:,.0f}")
    show["Discount %"]  = show["Discount %"].map(lambda x: f"{x:.0f}%")
    show["Cum Rev %"]   = show["Cum Rev %"].map(lambda x: f"{x:.1f}%")
    st.dataframe(show, use_container_width=True, height=420)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PAGE 6 — RECOMMENDATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif "Recommendations" in page:
    st.markdown("""<h1 style='color:#f1f5f9;font-size:30px;font-weight:800;margin-bottom:4px;'>
        Business Recommendations</h1>
        <p style='color:#94a3b8;font-size:13px;margin-bottom:16px;'>
        Auto-generated insights from Zepto's real product catalog and simulated demand data.</p>""",
        unsafe_allow_html=True)
    st.markdown("<div class='guide-box'>Auto-generated insights covering OOS alerts, restock priorities, "
                "discount optimisation opportunities, and revenue growth areas — derived directly from the data.</div>",
                unsafe_allow_html=True)

    recs = []

    # 1. OOS Class A SKUs
    if not sku_kpis.empty:
        oos_a = sku_kpis[(sku_kpis["abc_class"]=="A") & (sku_kpis["stockout_risk"]>=0.9)].nlargest(3,"total_revenue")
        for _, r in oos_a.iterrows():
            recs.append({"icon":"🚨","color":"#f43f5e",
                "title": f"Urgent Restock: {r['name']}",
                "body":  f"<strong>Class A</strong> SKU in <strong>{r['category']}</strong> is out of stock or critically low. "
                         f"Simulated revenue contribution: <strong>₹{r['total_revenue']:,.0f}</strong>. "
                         f"Reorder <strong>{r['reorder_qty']:,} units</strong> immediately to prevent revenue loss."})

        # 2. High-OOS categories
        if not cat_sum.empty:
            high_oos_cats = cat_sum[cat_sum["oos_rate"] > 25].nlargest(2,"oos_rate")
            for _, c in high_oos_cats.iterrows():
                recs.append({"icon":"⚠️","color":"#f59e0b",
                    "title": f"{c['oos_rate']:.0f}% OOS Rate in {c['category']}",
                    "body":  f"Over a quarter of SKUs in <strong>{c['category']}</strong> are currently out of stock. "
                             f"This category has <strong>{int(c.get('sku_count',0))} SKUs</strong> with avg MRP of "
                             f"<strong>₹{c.get('avg_mrp',0):.0f}</strong>. Prioritise replenishment to capture missed orders."})

        # 3. Overstock Class C
        if "days_of_supply" in sku_kpis.columns:
            overstock_c = sku_kpis[(sku_kpis["abc_class"]=="C") & (sku_kpis["days_of_supply"]>120)
                                    & (sku_kpis["days_of_supply"]<999)]
            if not overstock_c.empty:
                recs.append({"icon":"📦","color":"#06b6d4",
                    "title": f"Overstock Alert: {len(overstock_c)} Class C SKUs",
                    "body":  f"<strong>{len(overstock_c)}</strong> low-revenue (Class C) SKUs have more than "
                             f"<strong>120 days of supply</strong> on hand. Consider clearance promotions or "
                             f"reducing reorder quantities to free up working capital."})

    # 4. Discount opportunity
    low_disc_high_oos = raw[(raw["discount"] < 10) & (raw["oos"] == False)].nlargest(1,"mrp_rs")
    if not low_disc_high_oos.empty:
        r = low_disc_high_oos.iloc[0]
        recs.append({"icon":"💰","color":"#a855f7",
            "title": f"Discount Opportunity: {r['name']}",
            "body":  f"<strong>{r['Category']}</strong> SKU with MRP of <strong>₹{r['mrp_rs']:.0f}</strong> "
                     f"carries only <strong>{r['discount']:.0f}% discount</strong> — below the category average. "
                     f"Increasing the discount to 15–20% could drive significantly higher order volume."})

    # 5. Top revenue category growth
    if not cat_sum.empty:
        top_cat = cat_sum.nlargest(1,"revenue").iloc[0]
        recs.append({"icon":"🏆","color":"#10b981",
            "title": f"Growth Leader: {top_cat['category']}",
            "body":  f"<strong>{top_cat['category']}</strong> is the highest-revenue category with simulated revenue of "
                     f"<strong>₹{top_cat['revenue']:,.0f}</strong>. Increasing product width (adding more SKUs) "
                     f"or deepening discounts in this category could yield the highest incremental revenue."})

    # 6. High avg MRP category
    if not raw.empty:
        premium_cat = raw.groupby("Category")["mrp_rs"].mean().nlargest(1)
        cat_n = premium_cat.index[0]
        recs.append({"icon":"⭐","color":"#7c3aed",
            "title": f"Premium Opportunity: {cat_n}",
            "body":  f"<strong>{cat_n}</strong> has the highest avg MRP of <strong>₹{premium_cat.iloc[0]:.0f}</strong>. "
                     f"A premium/express delivery tier for this category could capture higher-margin customers "
                     f"willing to pay for convenience."})

    for rec in recs:
        st.markdown(f'<div class="rec-card" style="--bc:{rec["color"]};">'
                    f'<div style="font-size:17px;font-weight:700;color:#f1f5f9;margin-bottom:5px;">'
                    f'{rec["icon"]} {rec["title"]}</div>'
                    f'<div>{rec["body"]}</div></div>', unsafe_allow_html=True)

    if not recs:
        st.info("Run `python scripts/preprocess.py` to generate recommendations.")
