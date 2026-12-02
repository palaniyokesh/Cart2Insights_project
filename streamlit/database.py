"""
Cart2Insights - Streamlit Database Connection Module
Handles MySQL connectivity via SQLAlchemy and PyMySQL with automatic fallback to cleaned local CSV data.
"""

import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEANED_DIR = ROOT_DIR / "data" / "cleaned"

# Load environment variables
env_file = ROOT_DIR / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv(ROOT_DIR / ".env.example")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "cart2insights")
USE_LOCAL = os.getenv("USE_LOCAL_DATA", "false").lower() in ("true", "1", "yes")


def get_db_engine():
    """Return an active SQLAlchemy database engine or None if unavailable."""
    if USE_LOCAL:
        return None
    try:
        connection_url = (
            f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
        )
        engine = create_engine(connection_url, pool_pre_ping=True, pool_recycle=3600)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine
    except Exception:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def load_table_from_db(query: str) -> pd.DataFrame:
    """Execute a SQL query against the MySQL database."""
    engine = get_db_engine()
    if engine is None:
        raise ConnectionError("MySQL database engine is not reachable.")
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


@st.cache_data(ttl=3600, show_spinner=False)
def load_csv_data(filename: str, parse_dates=None) -> pd.DataFrame:
    """Load a cleaned dataset CSV file from the data/cleaned directory."""
    path = CLEANED_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    return pd.read_csv(path, parse_dates=parse_dates)
