"""
Cart2Insights – Streamlit Dashboard
=====================================
Interactive e-commerce analytics dashboard.
Run: streamlit run streamlit/app.py
"""

import streamlit as st

# ── Page config must be first Streamlit call ──────────────────────────────────
st.set_page_config(
    page_title="Cart2Insights | E-Commerce Analytics",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
import os

# ── Path setup ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "streamlit"))

CLEANED = ROOT / "data" / "cleaned"


# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADING (cached)
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(show_spinner="Loading data …")
def load_all():
    items     = pd.read_csv(CLEANED / "order_items.csv",
                            usecols=["order_id", "product_id", "seller_id", "price"])
    payments  = pd.read_csv(CLEANED / "order_payments.csv",
                            usecols=["order_id", "payment_type", "payment_value"])
    reviews   = pd.read_csv(CLEANED / "order_reviews.csv",
                            usecols=["order_id", "review_score"])
    products  = pd.read_csv(CLEANED / "products.csv",
                            usecols=["product_id", "product_category_name_english"])
    customers = pd.read_csv(CLEANED / "customers.csv",
                            usecols=["customer_id", "customer_state"])
    order_ft  = pd.read_csv(
        CLEANED / "order_features.csv",
        usecols=[
            "order_id", "customer_id", "order_status",
            "order_purchase_timestamp", "total_order_value",
            "purchase_month", "delivery_days", "delay_days", "is_delayed",
        ],
        parse_dates=["order_purchase_timestamp"],
    )
    delivered = order_ft[order_ft["order_status"] == "delivered"].copy()
    delivered["purchase_month"] = delivered["order_purchase_timestamp"].dt.to_period("M").astype(str)
    cust_ft   = pd.read_csv(CLEANED / "customer_features.csv")
    seller_ft = pd.read_csv(CLEANED / "seller_features.csv")
    cat_ft    = pd.read_csv(CLEANED / "category_features.csv")
    return (items, payments, reviews, products,
            customers, delivered, cust_ft, seller_ft, cat_ft)


try:
    (items, payments, reviews, products,
     customers, delivered, cust_ft, seller_ft, cat_ft) = load_all()
    DATA_OK = True
except Exception as e:
    DATA_OK = False
    DATA_ERR = str(e)


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR NAVIGATION & GLOBAL FILTERS
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/shopping-cart.png", width=80)
    st.title("Cart2Insights")
    st.caption("E-Commerce Analytics Dashboard")
    st.divider()

    section = st.radio(
        "Navigate to",
        [
            "🏠 Business Overview",
            "📈 Sales Analysis",
            "👥 Customer Analysis",
            "🏪 Seller & Product Analysis",
            "🚚 Delivery Analysis",
            "⭐ Customer Experience",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.subheader("🔍 Global Filters")

    if DATA_OK:
        min_date = delivered["order_purchase_timestamp"].min().date()
        max_date = delivered["order_purchase_timestamp"].max().date()

        date_range = st.date_input(
            "Order Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        # Category filter
        all_cats = sorted(
            cat_ft["category"].dropna().unique().tolist()
        )
        sel_cats = st.multiselect(
            "Product Categories",
            options=["All"] + all_cats,
            default=["All"],
        )

        # State filter
        all_states = sorted(customers["customer_state"].dropna().unique().tolist())
        sel_states = st.multiselect(
            "Customer States",
            options=["All"] + all_states,
            default=["All"],
        )

        st.divider()
        st.caption("Dataset: Brazilian Olist (2016–2018)")
        st.caption("GUVI–HCL Academic Project")


# ── Helper: apply date filter ──────────────────────────────────────────────────
def filter_delivered(df: pd.DataFrame) -> pd.DataFrame:
    if not DATA_OK:
        return df
    df_min = df["order_purchase_timestamp"].min()
    df_max = df["order_purchase_timestamp"].max()
    start = pd.Timestamp(date_range[0]) if len(date_range) >= 1 else df_min
    end   = pd.Timestamp(date_range[1]) if len(date_range) >= 2 else df_max
    if start <= df_min and end >= df_max:
        return df
    mask  = (df["order_purchase_timestamp"] >= start) & (df["order_purchase_timestamp"] <= end)
    return df.loc[mask]


def kpi_card(col, label: str, value, delta=None, prefix="", suffix=""):
    with col:
        if delta is not None:
            st.metric(label, f"{prefix}{value:,.0f}{suffix}", delta=delta)
        else:
            st.metric(label, f"{prefix}{value:,.0f}{suffix}")


# ══════════════════════════════════════════════════════════════════════════════
# ERROR STATE
# ══════════════════════════════════════════════════════════════════════════════
if not DATA_OK:
    st.error(f"⚠️ Could not load cleaned data: {DATA_ERR}")
    st.info("Run the cleaning pipeline first:\n```\npython scripts/data_cleaning.py\npython scripts/feature_engineering.py\n```")
    st.stop()


# ── Apply global date filter ───────────────────────────────────────────────────
filt_delivered = filter_delivered(delivered)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 – BUSINESS OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if section == "🏠 Business Overview":
    st.title("🏠 Business Overview")
    st.caption("High-level KPIs for delivered orders in selected date range.")
    st.divider()

    total_revenue  = filt_delivered["total_order_value"].sum()
    total_orders   = filt_delivered["order_id"].nunique()
    total_customers= filt_delivered["customer_id"].nunique()
    avg_order_val  = filt_delivered["total_order_value"].mean()
    total_sellers  = items.merge(filt_delivered[["order_id"]], on="order_id")["seller_id"].nunique()
    rev_data       = reviews.merge(filt_delivered[["order_id"]], on="order_id")
    avg_review     = rev_data["review_score"].mean()

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("💰 Total Revenue",    f"R$ {total_revenue:,.0f}")
    c2.metric("📦 Total Orders",     f"{total_orders:,}")
    c3.metric("👥 Customers",        f"{total_customers:,}")
    c4.metric("🏪 Sellers",          f"{total_sellers:,}")
    c5.metric("🧾 Avg Order Value",  f"R$ {avg_order_val:,.2f}")
    c6.metric("⭐ Avg Review Score", f"{avg_review:.2f} / 5")

    st.divider()

    col_l, col_r = st.columns(2)

    with col_l:
        st.subheader("📅 Monthly Revenue Trend")
        m_rev = (
            filt_delivered.groupby("purchase_month")["total_order_value"]
                           .sum()
                           .reset_index(name="Revenue")
                           .sort_values("purchase_month")
        )
        fig = px.area(m_rev, x="purchase_month", y="Revenue",
                      labels={"purchase_month":"Month","Revenue":"Revenue (BRL)"},
                      color_discrete_sequence=["#2196F3"])
        fig.update_layout(margin=dict(t=20,b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)

    with col_r:
        st.subheader("📦 Monthly Order Count")
        m_ord = (
            filt_delivered.groupby("purchase_month")
                           .size()
                           .reset_index(name="Orders")
                           .sort_values("purchase_month")
        )
        fig2 = px.bar(m_ord, x="purchase_month", y="Orders",
                      color="Orders", color_continuous_scale="Blues")
        fig2.update_layout(margin=dict(t=20,b=10), height=320, coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("⭐ Review Score Distribution")
        rscore = reviews.merge(filt_delivered[["order_id"]], on="order_id")["review_score"]
        score_counts = rscore.value_counts().sort_index().reset_index()
        score_counts.columns = ["Score","Count"]
        fig3 = px.bar(score_counts, x="Score", y="Count",
                      color="Score",
                      color_continuous_scale=["#e74c3c","#e67e22","#f1c40f","#2ecc71","#27ae60"])
        fig3.update_layout(margin=dict(t=20,b=10), height=280, coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with col_b:
        st.subheader("💳 Payment Method Split")
        pay_sub = payments.merge(filt_delivered[["order_id"]], on="order_id")
        pay_grp = pay_sub.groupby("payment_type")["payment_value"].sum().reset_index()
        fig4 = px.pie(pay_grp, values="payment_value", names="payment_type",
                      hole=0.45, color_discrete_sequence=px.colors.qualitative.Pastel)
        fig4.update_layout(margin=dict(t=20,b=10), height=280)
        st.plotly_chart(fig4, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 – SALES ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif section == "📈 Sales Analysis":
    st.title("📈 Sales Analysis")
    st.divider()

    # Merge items → products → delivered
    items_ext = (
        items.merge(filt_delivered[["order_id","order_purchase_timestamp","total_order_value","purchase_month"]],
                    on="order_id")
             .merge(products[["product_id","product_category_name_english"]], on="product_id", how="left")
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("💰 Revenue by Category (Top 15)")
        cat_rev = (
            items_ext.groupby("product_category_name_english")["price"]
                     .sum()
                     .reset_index(name="Revenue")
                     .dropna()
                     .nlargest(15, "Revenue")
        )
        fig = px.bar(cat_rev, x="Revenue", y="product_category_name_english",
                     orientation="h", color="Revenue",
                     color_continuous_scale="Blues",
                     labels={"product_category_name_english":"Category"})
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(height=480, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("📦 Top 15 Products by Orders")
        prod_orders = (
            items_ext.groupby("product_id")
                     .agg(Orders=("order_id","nunique"),
                          Revenue=("price","sum"),
                          Category=("product_category_name_english","first"))
                     .reset_index()
                     .nlargest(15, "Orders")
        )
        fig2 = px.bar(prod_orders, x="Orders", y="product_id",
                      orientation="h",
                      color="Category",
                      labels={"product_id":"Product ID"})
        fig2.update_yaxes(autorange="reversed", tickfont=dict(size=9))
        fig2.update_layout(height=480, margin=dict(t=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("🗺️ Revenue by Customer State")
        state_rev = (
            filt_delivered.merge(customers[["customer_id","customer_state"]], on="customer_id")
                           .groupby("customer_state")["total_order_value"]
                           .sum()
                           .reset_index(name="Revenue")
                           .sort_values("Revenue", ascending=False)
        )
        fig3 = px.bar(state_rev.head(15), x="customer_state", y="Revenue",
                      color="Revenue", color_continuous_scale="Viridis",
                      labels={"customer_state":"State"})
        fig3.update_layout(height=360, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("📅 Avg Order Value by Month")
        aov_month = (
            filt_delivered.groupby("purchase_month")["total_order_value"]
                           .mean()
                           .reset_index(name="Avg Order Value")
                           .sort_values("purchase_month")
        )
        fig4 = px.line(aov_month, x="purchase_month", y="Avg Order Value",
                       markers=True,
                       color_discrete_sequence=["#e67e22"])
        fig4.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig4, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 – CUSTOMER ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif section == "👥 Customer Analysis":
    st.title("👥 Customer Analysis")
    st.divider()

    # Filter customer features to date range via inner join
    cust_orders_in_range = filt_delivered["customer_id"].unique()
    cust_ft_filt = cust_ft[cust_ft["customer_state"].notna()].copy()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔁 Repeat vs New Customers")
        repeat_counts = cust_ft["is_repeat"].value_counts().reset_index()
        repeat_counts["label"] = repeat_counts["is_repeat"].map({0:"New",1:"Repeat"})
        fig = px.pie(repeat_counts, values="count", names="label",
                     color="label",
                     color_discrete_map={"New":"#3498db","Repeat":"#e74c3c"},
                     hole=0.4)
        fig.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("💰 Customer Spending Distribution")
        spending = cust_ft["total_spending"]
        cap99    = spending.quantile(0.99)
        fig2 = px.histogram(cust_ft[cust_ft["total_spending"] <= cap99],
                            x="total_spending", nbins=60,
                            color_discrete_sequence=["#9b59b6"],
                            labels={"total_spending":"Total Spending (BRL)"})
        fig2.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("🗺️ Customer Distribution by State")
        state_cust = (
            cust_ft.groupby("customer_state")["customer_unique_id"]
                   .count()
                   .reset_index(name="Customers")
                   .sort_values("Customers", ascending=False)
        )
        fig3 = px.bar(state_cust.head(15), x="customer_state", y="Customers",
                      color="Customers", color_continuous_scale="Teal",
                      labels={"customer_state":"State"})
        fig3.update_layout(height=360, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("🏆 Top 15 Customers by Spending")
        top_customers = cust_ft.nlargest(15, "total_spending")
        fig4 = px.bar(top_customers,
                      x="total_spending",
                      y="customer_unique_id",
                      orientation="h",
                      color="total_spending",
                      color_continuous_scale="YlOrRd",
                      labels={"total_spending":"Total Spending (BRL)",
                              "customer_unique_id":"Customer ID"})
        fig4.update_yaxes(autorange="reversed", tickfont=dict(size=9))
        fig4.update_layout(height=400, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig4, use_container_width=True)

    st.divider()
    st.subheader("📊 Customer Spending Tier Breakdown")
    if "spending_tier" in cust_ft.columns:
        tier_counts = cust_ft["spending_tier"].value_counts().reset_index()
        tier_counts.columns = ["Tier","Count"]
        fig5 = px.bar(tier_counts, x="Tier", y="Count",
                      color="Tier",
                      color_discrete_map={"Low":"#bdc3c7","Medium":"#3498db",
                                          "High":"#e67e22","Premium":"#e74c3c"})
        fig5.update_layout(height=300, margin=dict(t=20))
        st.plotly_chart(fig5, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 – SELLER & PRODUCT ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif section == "🏪 Seller & Product Analysis":
    st.title("🏪 Seller & Product Analysis")
    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🏆 Top 15 Sellers by Revenue")
        top_sell = seller_ft.nlargest(15, "total_revenue")
        fig = px.bar(top_sell, x="total_revenue", y="seller_id",
                     orientation="h",
                     color="total_revenue", color_continuous_scale="Blues",
                     labels={"total_revenue":"Revenue (BRL)","seller_id":"Seller ID"})
        fig.update_yaxes(autorange="reversed", tickfont=dict(size=8))
        fig.update_layout(height=460, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("⭐ Seller Revenue vs Avg Rating")
        cap_rev = seller_ft["total_revenue"].quantile(0.98)
        s_samp  = seller_ft[seller_ft["total_revenue"] <= cap_rev].dropna(subset=["avg_review"])
        fig2 = px.scatter(s_samp, x="total_orders", y="total_revenue",
                          size="total_items",
                          color="avg_review",
                          color_continuous_scale="RdYlGn",
                          range_color=[1,5],
                          hover_data=["seller_id","seller_state"],
                          labels={"total_orders":"Orders","total_revenue":"Revenue",
                                  "avg_review":"Avg Rating"})
        fig2.update_layout(height=460, margin=dict(t=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("📦 Category Performance")
        fig3 = px.scatter(cat_ft.dropna(subset=["category"]),
                          x="total_orders", y="total_revenue",
                          size="avg_price",
                          color="avg_review",
                          color_continuous_scale="RdYlGn",
                          range_color=[1,5],
                          hover_data=["category"],
                          text="category",
                          labels={"total_orders":"Orders","total_revenue":"Revenue",
                                  "avg_review":"Avg Rating"})
        fig3.update_traces(textposition="top center", textfont_size=8)
        fig3.update_layout(height=440, margin=dict(t=20))
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("🏪 Seller Distribution by State")
        state_sell = (
            seller_ft.groupby("seller_state")["seller_id"]
                     .count()
                     .reset_index(name="Sellers")
                     .sort_values("Sellers", ascending=False)
        )
        fig4 = px.bar(state_sell.head(10), x="seller_state", y="Sellers",
                      color="Sellers", color_continuous_scale="Purples",
                      labels={"seller_state":"State"})
        fig4.update_layout(height=440, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig4, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 – DELIVERY ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif section == "🚚 Delivery Analysis":
    st.title("🚚 Delivery Analysis")
    st.divider()

    dd = filt_delivered.dropna(subset=["delivery_days"])
    delayed_pct  = (dd["is_delayed"] == 1).mean() * 100
    avg_del_days = dd["delivery_days"].mean()
    median_delay = dd.loc[dd["is_delayed"]==1, "delay_days"].median()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📦 Avg Delivery Days",   f"{avg_del_days:.1f} days")
    c2.metric("⚠️ Delayed Orders",      f"{delayed_pct:.1f}%")
    c3.metric("⏱️ Median Delay",        f"{median_delay:.0f} days")
    c4.metric("✅ On-Time Rate",         f"{100-delayed_pct:.1f}%")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Delivery Days Distribution")
        cap = dd["delivery_days"].quantile(0.99)
        fig = px.histogram(dd[dd["delivery_days"] <= cap],
                           x="delivery_days", nbins=50,
                           color_discrete_sequence=["#f39c12"],
                           labels={"delivery_days":"Delivery Days"})
        fig.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("⏱️ On-Time vs Delayed")
        ontime_df = (
            dd["is_delayed"]
              .map({0:"On-Time", 1:"Delayed"})
              .value_counts()
              .reset_index()
        )
        ontime_df.columns = ["Status","Count"]
        fig2 = px.pie(ontime_df, values="Count", names="Status",
                      color="Status",
                      color_discrete_map={"On-Time":"#2ecc71","Delayed":"#e74c3c"},
                      hole=0.45)
        fig2.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("🗺️ Avg Delivery Days by State")
        state_del = (
            dd.merge(customers[["customer_id","customer_state"]], on="customer_id")
              .groupby("customer_state")["delivery_days"]
              .mean()
              .reset_index(name="Avg Delivery Days")
              .sort_values("Avg Delivery Days", ascending=False)
        )
        fig3 = px.bar(state_del.head(15), x="customer_state", y="Avg Delivery Days",
                      color="Avg Delivery Days", color_continuous_scale="Reds",
                      labels={"customer_state":"State"})
        fig3.update_layout(height=360, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("⭐ Delivery Status vs Review Score")
        rev_del = (
            dd.merge(reviews[["order_id","review_score"]], on="order_id", how="inner")
              .dropna(subset=["review_score","is_delayed"])
        )
        rev_del["delivery_status"] = rev_del["is_delayed"].map({0:"On-Time",1:"Delayed"})
        avg_scores = (
            rev_del.groupby(["delivery_status","review_score"])
                   .size()
                   .reset_index(name="Count")
        )
        fig4 = px.bar(avg_scores, x="review_score", y="Count",
                      color="delivery_status", barmode="group",
                      color_discrete_map={"On-Time":"#2ecc71","Delayed":"#e74c3c"},
                      labels={"review_score":"Review Score",
                              "delivery_status":"Delivery Status"})
        fig4.update_layout(height=360, margin=dict(t=20))
        st.plotly_chart(fig4, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 – CUSTOMER EXPERIENCE
# ══════════════════════════════════════════════════════════════════════════════
elif section == "⭐ Customer Experience":
    st.title("⭐ Customer Experience")
    st.divider()

    rev_sub = reviews.merge(filt_delivered[["order_id"]], on="order_id", how="inner")
    avg_scr = rev_sub["review_score"].mean()
    pct_5   = (rev_sub["review_score"] == 5).mean() * 100
    pct_1   = (rev_sub["review_score"] == 1).mean() * 100

    c1, c2, c3 = st.columns(3)
    c1.metric("⭐ Avg Review Score", f"{avg_scr:.2f} / 5")
    c2.metric("😍 5-Star Reviews",   f"{pct_5:.1f}%")
    c3.metric("😡 1-Star Reviews",   f"{pct_1:.1f}%")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⭐ Review Score Distribution")
        score_dist = rev_sub["review_score"].value_counts().sort_index().reset_index()
        score_dist.columns = ["Score","Count"]
        score_dist["pct"] = (score_dist["Count"] / score_dist["Count"].sum() * 100).round(1)
        colors = ["#e74c3c","#e67e22","#f1c40f","#2ecc71","#27ae60"]
        fig = px.bar(score_dist, x="Score", y="Count",
                     color="Score",
                     color_discrete_sequence=colors,
                     text="pct",
                     labels={"Count":"Number of Reviews"})
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(height=360, margin=dict(t=20), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("📦 Avg Review Score by Category")
        cat_rev_score = (
            cat_ft.dropna(subset=["category"])
                  .query("total_orders >= 50")
                  .sort_values("avg_review", ascending=False)
                  .head(20)
        )
        fig2 = px.bar(cat_rev_score,
                      x="avg_review", y="category",
                      orientation="h",
                      color="avg_review",
                      color_continuous_scale="RdYlGn",
                      range_color=[1,5],
                      labels={"avg_review":"Avg Score","category":"Category"})
        fig2.update_yaxes(autorange="reversed")
        fig2.update_layout(height=440, margin=dict(t=20), coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    st.subheader("📅 Review Score Trend Over Time")
    rev_trend = (
        filt_delivered[["order_id","order_purchase_timestamp","purchase_month"]]
            .merge(reviews[["order_id","review_score"]], on="order_id", how="inner")
            .groupby("purchase_month")["review_score"]
            .mean()
            .reset_index(name="Avg Score")
            .sort_values("purchase_month")
    )
    fig3 = px.line(rev_trend, x="purchase_month", y="Avg Score",
                   markers=True,
                   color_discrete_sequence=["#8e44ad"],
                   labels={"purchase_month":"Month"})
    fig3.update_layout(height=300, margin=dict(t=20), yaxis_range=[1,5])
    st.plotly_chart(fig3, use_container_width=True)

    st.divider()
    with st.expander("🔬 Statistical Analysis Summary"):
        stat_path = ROOT / "outputs" / "reports" / "statistical_analysis_results.csv"
        if stat_path.exists():
            stat_df = pd.read_csv(stat_path)
            for _, row in stat_df.iterrows():
                st.markdown(f"### {row['Test']}")
                st.markdown(f"**Business Question:** {row['Business Question']}")
                col_a, col_b = st.columns(2)
                col_a.markdown(f"- **H₀:** {row['H0']}")
                col_b.markdown(f"- **H₁:** {row['H1']}")
                sig_color = "🟢" if "REJECT" in str(row["Decision"]) else "🔴"
                st.markdown(f"**Result:** Statistic = `{row['Statistic']}`, p-value = `{row['p-value']}` → {sig_color} **{row['Decision']}**")
                st.info(f"💡 **Business Insight:** {row['Business Insight']}")
                st.divider()
        else:
            st.info("Run `python scripts/eda_statistical.py` to generate the statistical report.")
