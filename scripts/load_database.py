"""
Cart2Insights – MySQL Database Loader
=======================================
Loads cleaned CSV data into MySQL via SQLAlchemy.
Run: python scripts/load_database.py

Requires a running MySQL server and a configured .env file.
"""

import os
import sys
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# ─── Paths ────────────────────────────────────────────────────────────────────
ROOT        = Path(__file__).parent.parent
CLEANED_DIR = ROOT / "data" / "cleaned"
DB_DIR      = ROOT / "database"

# ─── Load environment variables ───────────────────────────────────────────────
env_path = ROOT / ".env"
if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv(ROOT / ".env.example")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "cart2insights")


def get_engine(db_name: str = None):
    """Return SQLAlchemy engine. db_name=None connects without a schema."""
    schema = db_name or ""
    url = (
        f"mysql+pymysql://{DB_USER}:{DB_PASS}"
        f"@{DB_HOST}:{DB_PORT}/{schema}"
        f"?charset=utf8mb4"
    )
    return create_engine(url, pool_pre_ping=True)


def create_database():
    """Create the database schema (runs schema.sql)."""
    engine = get_engine()           # connect without schema first
    schema_sql = (DB_DIR / "schema.sql").read_text(encoding="utf-8")

    # Split on semicolons but skip empty statements
    statements = [s.strip() for s in schema_sql.split(";") if s.strip()]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
    print("[DB] Schema created successfully.")


def load_table(engine, df: pd.DataFrame, table_name: str, if_exists: str = "append", chunksize: int = 5000):
    """Load a DataFrame into MySQL table."""
    rows = df.to_sql(table_name, con=engine, if_exists=if_exists,
                     index=False, chunksize=chunksize)
    print(f"[DB] Loaded {len(df):,} rows → {table_name}")
    return rows


def load_all():
    engine = get_engine(DB_NAME)

    # ── 1. Category translation ────────────────────────────────────────────
    trans = pd.read_csv(CLEANED_DIR / "product_category_name_translation.csv")
    # Clear and reload (avoid PK conflicts on rerun)
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE product_category_translation"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, trans, "product_category_translation")

    # ── 2. Geolocation (aggregated, no FK) ────────────────────────────────
    geo = pd.read_csv(CLEANED_DIR / "geolocation.csv")
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE geolocation"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, geo, "geolocation")

    # ── 3. Customers ──────────────────────────────────────────────────────
    customers = pd.read_csv(CLEANED_DIR / "customers.csv")
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE customers"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, customers, "customers")

    # ── 4. Sellers ────────────────────────────────────────────────────────
    sellers = pd.read_csv(CLEANED_DIR / "sellers.csv")
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE sellers"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, sellers, "sellers")

    # ── 5. Products ───────────────────────────────────────────────────────
    products = pd.read_csv(CLEANED_DIR / "products.csv")
    # Select only the columns the schema expects
    prod_cols = [
        "product_id", "product_category_name", "product_category_name_english",
        "product_name_lenght", "product_description_lenght", "product_photos_qty",
        "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"
    ]
    products = products[[c for c in prod_cols if c in products.columns]]
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE products"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, products, "products")

    # ── 6. Orders ─────────────────────────────────────────────────────────
    orders = pd.read_csv(CLEANED_DIR / "orders.csv")
    ord_cols = [
        "order_id", "customer_id", "order_status",
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
        "delivery_days", "delay_days", "is_delayed"
    ]
    orders = orders[[c for c in ord_cols if c in orders.columns]]
    # Convert is_delayed to plain int (MySQL TINYINT)
    orders["is_delayed"] = pd.to_numeric(orders["is_delayed"], errors="coerce").fillna(0).astype(int)
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE orders"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, orders, "orders")

    # ── 7. Order Items ────────────────────────────────────────────────────
    items = pd.read_csv(CLEANED_DIR / "order_items.csv")
    item_cols = [
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date", "price", "freight_value", "total_value"
    ]
    items = items[[c for c in item_cols if c in items.columns]]
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE order_items"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, items, "order_items")

    # ── 8. Payments ───────────────────────────────────────────────────────
    payments = pd.read_csv(CLEANED_DIR / "order_payments.csv")
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE order_payments"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, payments, "order_payments")

    # ── 9. Reviews ────────────────────────────────────────────────────────
    reviews = pd.read_csv(CLEANED_DIR / "order_reviews.csv")
    rev_cols = [
        "review_id", "order_id", "review_score",
        "review_comment_title", "review_comment_message",
        "review_creation_date", "review_answer_timestamp"
    ]
    reviews = reviews[[c for c in rev_cols if c in reviews.columns]]
    # Drop duplicate (review_id, order_id) combinations
    reviews = reviews.drop_duplicates(subset=["review_id", "order_id"])
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("TRUNCATE TABLE order_reviews"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    load_table(engine, reviews, "order_reviews")

    print("\n[DB] ✅ All tables loaded successfully.")

    # ── Validation ────────────────────────────────────────────────────────
    print("\n[DB] Row count validation:")
    tables = ["product_category_translation", "geolocation", "customers",
              "sellers", "products", "orders", "order_items",
              "order_payments", "order_reviews"]
    with engine.connect() as conn:
        for t in tables:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"  {t}: {cnt:,} rows")


def main():
    print("=" * 60)
    print("Cart2Insights – MySQL Database Loader")
    print("=" * 60)
    print(f"Connecting to MySQL at {DB_HOST}:{DB_PORT} as '{DB_USER}'…")
    try:
        engine_test = get_engine()
        with engine_test.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[DB] Connection successful.")
    except Exception as e:
        print(f"[DB] ❌ Connection failed: {e}")
        print("\nTo set up MySQL:")
        print("  1. Install MySQL Server")
        print("  2. Copy .env.example to .env and fill in credentials")
        print("  3. Re-run this script")
        sys.exit(1)

    print("[DB] Creating/updating schema …")
    create_database()

    print("[DB] Loading cleaned data …")
    load_all()
    print("=" * 60)


if __name__ == "__main__":
    main()

