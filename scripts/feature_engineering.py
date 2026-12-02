"""
Cart2Insights – Feature Engineering
=====================================
Builds enriched, analysis-ready DataFrames from cleaned data.
Run: python scripts/feature_engineering.py  (or via Notebook 05)
"""

import pandas as pd
import numpy as np
from pathlib import Path

CLEANED_DIR = Path(__file__).parent.parent / "data" / "cleaned"
OUTPUT_DIR  = Path(__file__).parent.parent / "data" / "cleaned"


def load(name: str) -> pd.DataFrame:
    df = pd.read_csv(CLEANED_DIR / name, parse_dates=True)
    return df


def parse_date_cols(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


# ─── Feature Set 1: Order-Level Features ─────────────────────────────────────
def build_order_features() -> pd.DataFrame:
    orders   = parse_date_cols(load("orders.csv"),
                               ["order_purchase_timestamp",
                                "order_delivered_customer_date",
                                "order_estimated_delivery_date"])
    items    = load("order_items.csv")
    payments = load("order_payments.csv")
    reviews  = load("order_reviews.csv")

    # ── Aggregate items per order ─────────────────────────────────────────
    item_agg = (
        items.groupby("order_id")
             .agg(item_count        = ("order_item_id", "max"),
                  total_product_rev = ("price",          "sum"),
                  total_freight     = ("freight_value",  "sum"),
                  total_order_value = ("total_value",    "sum"))
             .reset_index()
    )

    # ── Aggregate payments per order (handle multiple payment methods) ────
    pay_agg = (
        payments.groupby("order_id")
                .agg(total_payment    = ("payment_value",        "sum"),
                     payment_types    = ("payment_type",          lambda x: "|".join(sorted(set(x)))),
                     primary_payment  = ("payment_type",          "first"),
                     installments     = ("payment_installments",  "max"))
                .reset_index()
    )

    # ── Review per order (take first if duplicates) ────────────────────────
    rev_agg = (
        reviews.groupby("order_id")
               .agg(review_score = ("review_score", "first"))
               .reset_index()
    )

    # ── Merge all ──────────────────────────────────────────────────────────
    df = (orders
          .merge(item_agg, on="order_id", how="left")
          .merge(pay_agg,  on="order_id", how="left")
          .merge(rev_agg,  on="order_id", how="left"))

    # ── Delivery features (recalculate cleanly) ────────────────────────────
    df["delivery_days"] = pd.to_numeric(df.get("delivery_days"), errors="coerce")
    df["delay_days"]    = pd.to_numeric(df.get("delay_days"),    errors="coerce")
    df["is_delayed"]    = (df["delay_days"] > 0).astype("Int64")

    # ── Purchase time features ─────────────────────────────────────────────
    df["purchase_month"]     = df["order_purchase_timestamp"].dt.to_period("M").astype(str)
    df["purchase_year"]      = df["order_purchase_timestamp"].dt.year
    df["purchase_dayofweek"] = df["order_purchase_timestamp"].dt.day_name()
    df["purchase_hour"]      = df["order_purchase_timestamp"].dt.hour

    df.to_csv(OUTPUT_DIR / "order_features.csv", index=False)
    print(f"[FE] order_features.csv: {df.shape}")
    return df


# ─── Feature Set 2: Customer-Level Features ───────────────────────────────────
def build_customer_features(order_features: pd.DataFrame) -> pd.DataFrame:
    customers = load("customers.csv")

    delivered = order_features[order_features["order_status"] == "delivered"].copy()

    cust_agg = (
        delivered.merge(customers[["customer_id", "customer_unique_id"]], on="customer_id")
                 .groupby("customer_unique_id")
                 .agg(total_orders    = ("order_id",          "nunique"),
                      total_spending  = ("total_order_value", "sum"),
                      avg_order_value = ("total_order_value", "mean"),
                      avg_review      = ("review_score",      "mean"),
                      first_purchase  = ("order_purchase_timestamp", "min"),
                      last_purchase   = ("order_purchase_timestamp", "max"))
                 .reset_index()
    )

    cust_agg["total_spending"]  = cust_agg["total_spending"].round(2)
    cust_agg["avg_order_value"] = cust_agg["avg_order_value"].round(2)
    cust_agg["is_repeat"]       = (cust_agg["total_orders"] > 1).astype(int)

    # CLV tier
    cust_agg["spending_tier"] = pd.qcut(
        cust_agg["total_spending"],
        q=4,
        labels=["Low", "Medium", "High", "Premium"],
        duplicates="drop",
    )

    # Merge city/state
    cust_state = (
        customers.groupby("customer_unique_id")
                 .agg(customer_state = ("customer_state", "first"),
                      customer_city  = ("customer_city",  "first"))
                 .reset_index()
    )
    cust_agg = cust_agg.merge(cust_state, on="customer_unique_id", how="left")

    cust_agg.to_csv(OUTPUT_DIR / "customer_features.csv", index=False)
    print(f"[FE] customer_features.csv: {cust_agg.shape}")
    return cust_agg


# ─── Feature Set 3: Seller-Level Features ────────────────────────────────────
def build_seller_features(order_features: pd.DataFrame) -> pd.DataFrame:
    sellers = load("sellers.csv")
    items   = load("order_items.csv")

    # Merge order info into items
    ord_info = order_features[["order_id", "order_status", "review_score",
                                "delivery_days", "is_delayed"]].copy()
    items = items.merge(ord_info, on="order_id", how="left")
    delivered_items = items[items["order_status"] == "delivered"].copy()

    seller_agg = (
        delivered_items.groupby("seller_id")
                       .agg(total_orders     = ("order_id",       "nunique"),
                            total_items      = ("order_item_id",  "count"),
                            total_revenue    = ("price",          "sum"),
                            avg_price        = ("price",          "mean"),
                            avg_freight      = ("freight_value",  "mean"),
                            avg_review       = ("review_score",   "mean"),
                            avg_delivery_days= ("delivery_days",  "mean"),
                            delayed_orders   = ("is_delayed",     "sum"))
                       .reset_index()
    )
    seller_agg["total_revenue"]     = seller_agg["total_revenue"].round(2)
    seller_agg["avg_price"]         = seller_agg["avg_price"].round(2)
    seller_agg["avg_review"]        = seller_agg["avg_review"].round(2)
    seller_agg["avg_delivery_days"] = seller_agg["avg_delivery_days"].round(1)
    seller_agg["delay_rate"]        = (
        seller_agg["delayed_orders"] / seller_agg["total_orders"]
    ).round(3)

    seller_agg = seller_agg.merge(
        sellers[["seller_id", "seller_state", "seller_city"]], on="seller_id", how="left"
    )

    seller_agg.to_csv(OUTPUT_DIR / "seller_features.csv", index=False)
    print(f"[FE] seller_features.csv: {seller_agg.shape}")
    return seller_agg


# ─── Feature Set 4: Product/Category Features ────────────────────────────────
def build_product_features(order_features: pd.DataFrame) -> pd.DataFrame:
    products = load("products.csv")
    items    = load("order_items.csv")

    ord_info = order_features[["order_id", "order_status", "review_score"]].copy()
    items    = items.merge(ord_info,  on="order_id",   how="left")
    items    = items.merge(products[["product_id", "product_category_name_english"]],
                           on="product_id", how="left")
    delivered = items[items["order_status"] == "delivered"].copy()

    # Product-level
    prod_agg = (
        delivered.groupby("product_id")
                 .agg(times_ordered   = ("order_id",    "nunique"),
                      total_revenue   = ("price",       "sum"),
                      avg_price       = ("price",       "mean"),
                      avg_review      = ("review_score","mean"),
                      category        = ("product_category_name_english", "first"))
                 .reset_index()
    )
    prod_agg["total_revenue"] = prod_agg["total_revenue"].round(2)
    prod_agg["avg_price"]     = prod_agg["avg_price"].round(2)
    prod_agg["avg_review"]    = prod_agg["avg_review"].round(2)
    prod_agg.to_csv(OUTPUT_DIR / "product_features.csv", index=False)

    # Category-level
    cat_agg = (
        delivered.groupby("product_category_name_english")
                 .agg(total_orders  = ("order_id",    "nunique"),
                      total_items   = ("order_item_id","count"),
                      total_revenue = ("price",        "sum"),
                      avg_price     = ("price",        "mean"),
                      avg_review    = ("review_score", "mean"))
                 .reset_index()
                 .rename(columns={"product_category_name_english": "category"})
    )
    cat_agg["total_revenue"] = cat_agg["total_revenue"].round(2)
    cat_agg["avg_price"]     = cat_agg["avg_price"].round(2)
    cat_agg["avg_review"]    = cat_agg["avg_review"].round(2)
    cat_agg.to_csv(OUTPUT_DIR / "category_features.csv", index=False)

    print(f"[FE] product_features.csv: {prod_agg.shape}")
    print(f"[FE] category_features.csv: {cat_agg.shape}")
    return prod_agg, cat_agg


# ─── Main ─────────────────────────────────────────────────────────────────────
def run_all():
    print("=" * 60)
    print("Starting Feature Engineering Pipeline")
    print("=" * 60)
    order_feat   = build_order_features()
    cust_feat    = build_customer_features(order_feat)
    seller_feat  = build_seller_features(order_feat)
    prod_feat, cat_feat = build_product_features(order_feat)
    print("=" * 60)
    print("Feature engineering complete. Check data/cleaned/")
    print("=" * 60)
    return order_feat, cust_feat, seller_feat, prod_feat, cat_feat


if __name__ == "__main__":
    run_all()

