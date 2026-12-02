"""
Cart2Insights – Data Cleaning Pipeline
======================================
Cleans all Olist datasets and saves to data/cleaned/.
Run: python scripts/data_cleaning.py  (or via Notebook 03)
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
RAW_DIR     = Path(__file__).parent.parent / "data" / "raw"
CLEANED_DIR = Path(__file__).parent.parent / "data" / "cleaned"
CLEANED_DIR.mkdir(parents=True, exist_ok=True)

# ─── Helpers ──────────────────────────────────────────────────────────────────
def log(msg: str):
    print(f"[CLEAN] {msg}")


def load_csv(name: str) -> pd.DataFrame:
    path = RAW_DIR / name
    with open(path, "rb") as f:
        df = pd.read_csv(f)
    log(f"Loaded {name}: {df.shape}")
    return df


def save_cleaned(df: pd.DataFrame, name: str):
    out = CLEANED_DIR / name
    df.to_csv(out, index=False)
    log(f"Saved  {name}: {df.shape}")


def parse_dates(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


# ─── 1. Customers ─────────────────────────────────────────────────────────────
def clean_customers() -> pd.DataFrame:
    df = load_csv("olist_customers_dataset.csv")
    # No nulls found during inspection
    df["customer_state"] = df["customer_state"].str.upper().str.strip()
    df["customer_city"]  = df["customer_city"].str.lower().str.strip()
    # Drop duplicate customer_id (PK)
    before = len(df)
    df = df.drop_duplicates(subset=["customer_id"])
    log(f"  Customers – removed {before - len(df)} duplicate PKs")
    save_cleaned(df, "customers.csv")
    return df


# ─── 2. Sellers ───────────────────────────────────────────────────────────────
def clean_sellers() -> pd.DataFrame:
    df = load_csv("olist_sellers_dataset.csv")
    df["seller_state"] = df["seller_state"].str.upper().str.strip()
    df["seller_city"]  = df["seller_city"].str.lower().str.strip()
    before = len(df)
    df = df.drop_duplicates(subset=["seller_id"])
    log(f"  Sellers – removed {before - len(df)} duplicate PKs")
    save_cleaned(df, "sellers.csv")
    return df


# ─── 3. Products ──────────────────────────────────────────────────────────────
def clean_products() -> pd.DataFrame:
    df = load_csv("olist_products_dataset.csv")
    trans = load_csv("product_category_name_translation.csv")

    # Merge English category names
    df = df.merge(trans, on="product_category_name", how="left")

    # Fill nulls: category stays NaN (unknown), dimensions – fill with median
    num_cols = ["product_name_lenght", "product_description_lenght",
                "product_photos_qty", "product_weight_g",
                "product_length_cm", "product_height_cm", "product_width_cm"]
    for c in num_cols:
        median_val = df[c].median()
        filled = df[c].isnull().sum()
        df[c] = df[c].fillna(median_val)
        if filled:
            log(f"  Products: filled {filled} nulls in {c} with median {median_val:.2f}")

    # Convert to int where sensible
    for c in ["product_name_lenght", "product_description_lenght", "product_photos_qty"]:
        df[c] = df[c].astype(int)

    before = len(df)
    df = df.drop_duplicates(subset=["product_id"])
    log(f"  Products – removed {before - len(df)} duplicate PKs")

    save_cleaned(df, "products.csv")
    return df


# ─── 4. Orders ────────────────────────────────────────────────────────────────
def clean_orders() -> pd.DataFrame:
    df = load_csv("olist_orders_dataset.csv")

    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    df = parse_dates(df, date_cols)

    # ── Feature engineering: delivery metrics ─────────────────────────────
    delivered_mask = (
        df["order_delivered_customer_date"].notna() &
        df["order_purchase_timestamp"].notna()
    )
    df["delivery_days"] = np.where(
        delivered_mask,
        (df["order_delivered_customer_date"] - df["order_purchase_timestamp"]).dt.days,
        np.nan,
    )

    # Delay = actual delivery - estimated delivery (positive = late)
    delay_mask = (
        df["order_delivered_customer_date"].notna() &
        df["order_estimated_delivery_date"].notna()
    )
    df["delay_days"] = np.where(
        delay_mask,
        (df["order_delivered_customer_date"] - df["order_estimated_delivery_date"]).dt.days,
        np.nan,
    )
    df["is_delayed"] = (df["delay_days"] > 0).astype("Int64")

    # Remove negative delivery_days (data anomalies)
    neg = (df["delivery_days"] < 0).sum()
    df.loc[df["delivery_days"] < 0, "delivery_days"] = np.nan
    if neg:
        log(f"  Orders: nullified {neg} negative delivery_days")

    before = len(df)
    df = df.drop_duplicates(subset=["order_id"])
    log(f"  Orders – removed {before - len(df)} duplicate PKs")

    save_cleaned(df, "orders.csv")
    return df


# ─── 5. Order Items ───────────────────────────────────────────────────────────
def clean_order_items() -> pd.DataFrame:
    df = load_csv("olist_order_items_dataset.csv")
    df = parse_dates(df, ["shipping_limit_date"])

    # Validate price / freight not negative
    neg_price   = (df["price"]         < 0).sum()
    neg_freight = (df["freight_value"] < 0).sum()
    if neg_price:
        log(f"  OrderItems: {neg_price} negative prices set to NaN")
        df.loc[df["price"] < 0, "price"] = np.nan
    if neg_freight:
        log(f"  OrderItems: {neg_freight} negative freight set to NaN")
        df.loc[df["freight_value"] < 0, "freight_value"] = np.nan

    # Derived: total item value
    df["total_value"] = df["price"] + df["freight_value"]

    save_cleaned(df, "order_items.csv")
    return df


# ─── 6. Order Payments ────────────────────────────────────────────────────────
def clean_payments() -> pd.DataFrame:
    df = load_csv("olist_order_payments_dataset.csv")

    # Standardise payment_type
    df["payment_type"] = df["payment_type"].str.lower().str.strip()

    # Remove 'not_defined' payment types
    removed = (df["payment_type"] == "not_defined").sum()
    df = df[df["payment_type"] != "not_defined"].copy()
    if removed:
        log(f"  Payments: removed {removed} 'not_defined' rows")

    neg_val = (df["payment_value"] < 0).sum()
    if neg_val:
        df = df[df["payment_value"] >= 0].copy()
        log(f"  Payments: removed {neg_val} negative payment_value rows")

    save_cleaned(df, "order_payments.csv")
    return df


# ─── 7. Order Reviews ─────────────────────────────────────────────────────────
def clean_reviews() -> pd.DataFrame:
    df = load_csv("olist_order_reviews_dataset.csv")
    df = parse_dates(df, ["review_creation_date", "review_answer_timestamp"])

    # Fill text nulls with empty string
    for c in ["review_comment_title", "review_comment_message"]:
        df[c] = df[c].fillna("")

    # Validate score range 1-5
    invalid = (~df["review_score"].between(1, 5)).sum()
    if invalid:
        log(f"  Reviews: {invalid} out-of-range scores removed")
        df = df[df["review_score"].between(1, 5)].copy()

    save_cleaned(df, "order_reviews.csv")
    return df


# ─── 8. Geolocation ───────────────────────────────────────────────────────────
def clean_geolocation() -> pd.DataFrame:
    df = load_csv("olist_geolocation_dataset.csv")

    # Brazil bounding box: lat -34 to 6, lng -74 to -28
    before = len(df)
    df = df[
        df["geolocation_lat"].between(-34, 6) &
        df["geolocation_lng"].between(-74, -28)
    ].copy()
    log(f"  Geolocation: removed {before - len(df)} out-of-bounds rows")

    df["geolocation_state"] = df["geolocation_state"].str.upper().str.strip()
    df["geolocation_city"]  = df["geolocation_city"].str.lower().str.strip()

    # Keep only first occurrence per zip code for join purposes
    geo_agg = (
        df.groupby("geolocation_zip_code_prefix")
          .agg(geolocation_lat  = ("geolocation_lat",  "mean"),
               geolocation_lng  = ("geolocation_lng",  "mean"),
               geolocation_city = ("geolocation_city", "first"),
               geolocation_state= ("geolocation_state","first"))
          .reset_index()
    )
    save_cleaned(geo_agg, "geolocation.csv")
    return geo_agg


# ─── 9. Translation ───────────────────────────────────────────────────────────
def clean_translation() -> pd.DataFrame:
    df = load_csv("product_category_name_translation.csv")
    df = df.drop_duplicates()
    save_cleaned(df, "product_category_name_translation.csv")
    return df


# ─── Main ─────────────────────────────────────────────────────────────────────
def run_all():
    log("=" * 60)
    log("Starting Cart2Insights Data Cleaning Pipeline")
    log("=" * 60)
    clean_customers()
    clean_sellers()
    clean_products()
    clean_orders()
    clean_order_items()
    clean_payments()
    clean_reviews()
    clean_geolocation()
    clean_translation()
    log("=" * 60)
    log("Cleaning complete. Check data/cleaned/")
    log("=" * 60)


if __name__ == "__main__":
    run_all()

