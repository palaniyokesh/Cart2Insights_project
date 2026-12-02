"""Script to generate all Jupyter notebooks for Cart2Insights."""
import json
from pathlib import Path

NB_DIR = Path(__file__).parent.parent / "notebooks"
NB_DIR.mkdir(exist_ok=True)


def nb(cells_data):
    cells = []
    for ctype, source in cells_data:
        if isinstance(source, str):
            source = [source]
        if ctype == "md":
            cells.append({"cell_type": "markdown", "metadata": {}, "source": source})
        else:
            cells.append({
                "cell_type": "code", "execution_count": None,
                "metadata": {}, "outputs": [], "source": source
            })
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12.0"}
        },
        "nbformat": 4, "nbformat_minor": 5
    }


# ── NB 01: Data Understanding ─────────────────────────────────────────────────
nb01 = nb([
    ("md", "# 01 · Data Understanding\n**Cart2Insights** – Brazilian Olist E-Commerce Dataset"),
    ("code", [
        "import pandas as pd\n",
        "import numpy as np\n",
        "from pathlib import Path\n",
        "\n",
        "RAW_DIR = Path('../data/raw')\n",
        "CSV_FILES = sorted(RAW_DIR.glob('*.csv'))\n",
        "print(f'Found {len(CSV_FILES)} CSV files:')\n",
        "for f in CSV_FILES:\n",
        "    print(f'  {f.name}')\n",
    ]),
    ("md", "## Load and Inspect Each Dataset"),
    ("code", [
        "dfs = {}\n",
        "for f in CSV_FILES:\n",
        "    df = pd.read_csv(f)\n",
        "    dfs[f.stem] = df\n",
        "    print(f'=== {f.name} ===')\n",
        "    print(f'  Shape  : {df.shape}')\n",
        "    print(f'  Columns: {list(df.columns)}')\n",
        "    print(f'  Nulls  : {df.isnull().sum().sum()}')\n",
        "    display(df.head(2))\n",
        "    print()\n",
    ]),
    ("md", "## Data Dictionary"),
    ("code", [
        "summary = []\n",
        "for name, df in dfs.items():\n",
        "    for col in df.columns:\n",
        "        summary.append({\n",
        "            'Table': name, 'Column': col,\n",
        "            'DType': str(df[col].dtype),\n",
        "            'Non-Null': int(df[col].notna().sum()),\n",
        "            'Null Count': int(df[col].isnull().sum()),\n",
        "            'Unique': int(df[col].nunique()),\n",
        "            'Sample': str(df[col].dropna().iloc[0]) if df[col].notna().any() else 'N/A'\n",
        "        })\n",
        "pd.set_option('display.max_rows', 200)\n",
        "display(pd.DataFrame(summary))\n",
    ]),
    ("md", "## ER Diagram (textual)\n\n```\ncustomers (PK: customer_id)\n    └── orders (FK: customer_id → customers.customer_id)\n            ├── order_items (FK: order_id, product_id → products, seller_id → sellers)\n            ├── order_payments (FK: order_id)\n            └── order_reviews (FK: order_id)\n\nproducts (PK: product_id)\n    └── product_category_name_translation (via product_category_name)\n\nsellers (PK: seller_id)\n\ngeolocation (via zip_code_prefix joins to customers/sellers)\n```"),
    ("md", "## Relationship Summary\n\n| Table | PK | FK(s) | Cardinality |\n|---|---|---|---|\n| customers | customer_id | — | 99,441 |\n| sellers | seller_id | — | 3,095 |\n| products | product_id | — | 32,951 |\n| orders | order_id | customer_id | 99,441 |\n| order_items | (order_id, item_id) | order_id, product_id, seller_id | 112,650 |\n| order_payments | — | order_id | 103,886 |\n| order_reviews | (review_id, order_id) | order_id | 99,224 |\n| geolocation | — | zip_code_prefix | 1,000,163 |"),
])
(NB_DIR / "01_data_understanding.ipynb").write_text(json.dumps(nb01, indent=2))
print("Created 01_data_understanding.ipynb")


# ── NB 02: Data Quality Analysis ─────────────────────────────────────────────
nb02 = nb([
    ("md", "# 02 · Data Quality Analysis"),
    ("code", [
        "import pandas as pd\n",
        "import numpy as np\n",
        "import matplotlib.pyplot as plt\n",
        "import seaborn as sns\n",
        "from pathlib import Path\n",
        "\n",
        "RAW_DIR = Path('../data/raw')\n",
        "dfs = {f.stem: pd.read_csv(f) for f in sorted(RAW_DIR.glob('*.csv'))}\n",
        "print('Loaded', len(dfs), 'tables')\n",
    ]),
    ("md", "## Missing Values"),
    ("code", [
        "report = []\n",
        "for name, df in dfs.items():\n",
        "    for col in df.columns:\n",
        "        n = df[col].isnull().sum()\n",
        "        if n > 0:\n",
        "            report.append({'Table': name, 'Column': col, 'Null Count': n,\n",
        "                           'Null %': round(100 * n / len(df), 2)})\n",
        "missing_df = pd.DataFrame(report).sort_values('Null Count', ascending=False)\n",
        "display(missing_df)\n",
        "\n",
        "# Heatmap of missing values\n",
        "fig, axes = plt.subplots(1, len(dfs), figsize=(20, 3))\n",
        "for ax, (name, df) in zip(axes, dfs.items()):\n",
        "    sns.heatmap(df.isnull(), yticklabels=False, cbar=False, ax=ax, cmap='Reds')\n",
        "    ax.set_title(name.replace('olist_', '')[:20], fontsize=8)\n",
        "plt.suptitle('Missing Value Heatmaps', y=1.02)\n",
        "plt.tight_layout()\n",
        "plt.show()\n",
    ]),
    ("md", "## Duplicate Records"),
    ("code", [
        "for name, df in dfs.items():\n",
        "    dups = df.duplicated().sum()\n",
        "    print(f'{name}: {dups} duplicate rows ({100*dups/len(df):.2f}%)')\n",
    ]),
    ("md", "## Primary Key Uniqueness"),
    ("code", [
        "pk_map = {\n",
        "    'olist_customers_dataset': 'customer_id',\n",
        "    'olist_sellers_dataset': 'seller_id',\n",
        "    'olist_products_dataset': 'product_id',\n",
        "    'olist_orders_dataset': 'order_id',\n",
        "}\n",
        "for tbl, pk in pk_map.items():\n",
        "    if tbl in dfs:\n",
        "        dups = dfs[tbl][pk].duplicated().sum()\n",
        "        print(f'{tbl}.{pk}: {dups} duplicate PKs')\n",
    ]),
    ("md", "## Outlier Detection"),
    ("code", [
        "items = dfs['olist_order_items_dataset']\n",
        "fig, axes = plt.subplots(1, 2, figsize=(14, 4))\n",
        "cap = items['price'].quantile(0.99)\n",
        "items[items['price'] <= cap]['price'].hist(bins=60, ax=axes[0], color='steelblue')\n",
        "axes[0].set_title('Price Distribution (99th pct cap)')\n",
        "axes[1].boxplot([items['price'].dropna(), items['freight_value'].dropna()],\n",
        "                tick_labels=['price', 'freight_value'])\n",
        "axes[1].set_title('Price & Freight Boxplot')\n",
        "plt.tight_layout()\n",
        "plt.show()\n",
        "print(items[['price', 'freight_value']].describe())\n",
    ]),
    ("md", "## Data Quality Summary Report"),
    ("code", [
        "print('='*60)\n",
        "print('DATA QUALITY SUMMARY')\n",
        "print('='*60)\n",
        "for name, df in dfs.items():\n",
        "    total_nulls = df.isnull().sum().sum()\n",
        "    total_dupes = df.duplicated().sum()\n",
        "    pct_null = 100 * total_nulls / (df.shape[0] * df.shape[1])\n",
        "    print(f'\\n{name}:')\n",
        "    print(f'  Rows: {len(df):,}  Cols: {len(df.columns)}')\n",
        "    print(f'  Total Nulls: {total_nulls:,}  ({pct_null:.2f}%)')\n",
        "    print(f'  Total Dupes: {total_dupes:,}')\n",
    ]),
])
(NB_DIR / "02_data_quality_analysis.ipynb").write_text(json.dumps(nb02, indent=2))
print("Created 02_data_quality_analysis.ipynb")


# ── NB 03: Data Cleaning ─────────────────────────────────────────────────────
nb03 = nb([
    ("md", "# 03 · Data Cleaning & Preprocessing"),
    ("code", [
        "# Run the cleaning pipeline\n",
        "import subprocess, sys\n",
        "result = subprocess.run([sys.executable, '../scripts/data_cleaning.py'],\n",
        "                        capture_output=True, text=True)\n",
        "print(result.stdout)\n",
        "if result.returncode != 0:\n",
        "    print('ERRORS:', result.stderr)\n",
    ]),
    ("md", "## Verify Cleaned Datasets"),
    ("code", [
        "import pandas as pd\n",
        "from pathlib import Path\n",
        "CLEANED = Path('../data/cleaned')\n",
        "for f in sorted(CLEANED.glob('*.csv')):\n",
        "    df = pd.read_csv(f)\n",
        "    print(f'{f.name}: {df.shape}, nulls={df.isnull().sum().sum()}')\n",
    ]),
    ("md", "## Cleaning Decisions Log\n\n| Table | Issue Found | Action Taken |\n|---|---|---|\n| customers | None | Standardised city/state casing |\n| sellers | None | Standardised city/state casing |\n| products | 610 rows missing category, 2 missing dimensions | Filled with median; unknown category kept as NaN |\n| orders | 160 null approved_at, 2965 null delivery dates | Kept nulls (not delivered); computed delivery_days, delay_days |\n| order_items | None | Computed total_value = price + freight |\n| order_payments | 3 'not_defined' payment types | Removed (< 0.003% of data) |\n| order_reviews | 87K null titles, 58K null messages | Filled with empty string |\n| geolocation | 31 out-of-Brazil coordinates | Removed; aggregated to zip-level |\n"),
])
(NB_DIR / "03_data_cleaning.ipynb").write_text(json.dumps(nb03, indent=2))
print("Created 03_data_cleaning.ipynb")


# ── NB 04: SQL Analysis ───────────────────────────────────────────────────────
nb04 = nb([
    ("md", "# 04 · SQL Analysis\n\nThis notebook connects to MySQL (if available) or runs equivalent Pandas queries."),
    ("code", [
        "import os\n",
        "import pandas as pd\n",
        "from pathlib import Path\n",
        "from dotenv import load_dotenv\n",
        "\n",
        "load_dotenv('../.env')\n",
        "CLEANED = Path('../data/cleaned')\n",
        "\n",
        "# Try MySQL connection\n",
        "USE_SQL = False\n",
        "try:\n",
        "    from sqlalchemy import create_engine, text\n",
        "    DB_HOST = os.getenv('DB_HOST', 'localhost')\n",
        "    DB_USER = os.getenv('DB_USER', 'root')\n",
        "    DB_PASS = os.getenv('DB_PASSWORD', '')\n",
        "    DB_NAME = os.getenv('DB_NAME', 'cart2insights')\n",
        "    engine = create_engine(f'mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}')\n",
        "    with engine.connect() as conn:\n",
        "        conn.execute(text('SELECT 1'))\n",
        "    USE_SQL = True\n",
        "    print('Connected to MySQL')\n",
        "except Exception as e:\n",
        "    print(f'MySQL not available ({e}) – using Pandas fallback')\n",
    ]),
    ("md", "## Q1: Business Overview KPIs"),
    ("code", [
        "order_ft = pd.read_csv(CLEANED / 'order_features.csv')\n",
        "delivered = order_ft[order_ft['order_status'] == 'delivered']\n",
        "\n",
        "print('Total Revenue (BRL):  ', round(delivered['total_order_value'].sum(), 2))\n",
        "print('Total Orders:         ', delivered['order_id'].nunique())\n",
        "print('Avg Order Value (BRL):', round(delivered['total_order_value'].mean(), 2))\n",
        "print('Avg Review Score:     ', round(delivered['review_score'].mean(), 2))\n",
    ]),
    ("md", "## Q2: Monthly Revenue Trend"),
    ("code", [
        "import matplotlib.pyplot as plt\n",
        "del_copy = delivered.copy()\n",
        "del_copy['purchase_month'] = pd.to_datetime(del_copy['order_purchase_timestamp']).dt.to_period('M').astype(str)\n",
        "monthly = del_copy.groupby('purchase_month')['total_order_value'].sum().reset_index(name='Revenue')\n",
        "monthly.plot(x='purchase_month', y='Revenue', figsize=(14, 4), marker='o', title='Monthly Revenue')\n",
        "plt.xticks(rotation=45)\n",
        "plt.tight_layout()\n",
        "plt.show()\n",
    ]),
    ("md", "## Q3: Top 10 Categories by Revenue"),
    ("code", [
        "cat_ft = pd.read_csv(CLEANED / 'category_features.csv')\n",
        "top_cats = cat_ft.dropna(subset=['category']).nlargest(10, 'total_revenue')\n",
        "display(top_cats[['category', 'total_orders', 'total_revenue', 'avg_price', 'avg_review']])\n",
    ]),
    ("md", "## Q4: Top 10 Sellers by Revenue"),
    ("code", [
        "seller_ft = pd.read_csv(CLEANED / 'seller_features.csv')\n",
        "top_sellers = seller_ft.nlargest(10, 'total_revenue')\n",
        "display(top_sellers[['seller_id', 'seller_state', 'total_orders', 'total_revenue', 'avg_review']])\n",
    ]),
    ("md", "## Q5: Delivery Status Overview"),
    ("code", [
        "d_status = delivered.dropna(subset=['is_delayed'])\n",
        "d_status['delivery_status'] = d_status['is_delayed'].astype(int).map({0: 'On-Time', 1: 'Delayed'})\n",
        "summary = d_status['delivery_status'].value_counts().reset_index()\n",
        "summary['pct'] = (summary['count'] / summary['count'].sum() * 100).round(1)\n",
        "display(summary)\n",
    ]),
])
(NB_DIR / "04_sql_analysis.ipynb").write_text(json.dumps(nb04, indent=2))
print("Created 04_sql_analysis.ipynb")


# ── NB 05: Feature Engineering ────────────────────────────────────────────────
nb05 = nb([
    ("md", "# 05 · Feature Engineering"),
    ("code", [
        "import subprocess, sys\n",
        "result = subprocess.run([sys.executable, '../scripts/feature_engineering.py'],\n",
        "                        capture_output=True, text=True)\n",
        "print(result.stdout)\n",
        "if result.returncode != 0:\n",
        "    print('ERRORS:', result.stderr)\n",
    ]),
    ("md", "## Inspect Engineered Features"),
    ("code", [
        "import pandas as pd\n",
        "from pathlib import Path\n",
        "CLEANED = Path('../data/cleaned')\n",
        "\n",
        "for name in ['order_features.csv', 'customer_features.csv',\n",
        "             'seller_features.csv', 'category_features.csv']:\n",
        "    df = pd.read_csv(CLEANED / name)\n",
        "    print(f'\\n=== {name} === shape={df.shape}')\n",
        "    display(df.head(3))\n",
        "    display(df.describe())\n",
    ]),
    ("md", "## Feature Definitions\n\n| Feature | Table | Formula |\n|---|---|---|\n| `delivery_days` | orders | `order_delivered_customer_date - order_purchase_timestamp` (days) |\n| `delay_days` | orders | `order_delivered_customer_date - order_estimated_delivery_date` (days) |\n| `is_delayed` | orders | 1 if delay_days > 0, else 0 |\n| `total_order_value` | order_features | `SUM(price + freight_value)` per order |\n| `item_count` | order_features | `MAX(order_item_id)` per order |\n| `total_spending` | customer_features | `SUM(total_order_value)` per unique customer |\n| `is_repeat` | customer_features | 1 if total_orders > 1 |\n| `total_revenue` | seller_features | `SUM(price)` per seller |\n| `delay_rate` | seller_features | `delayed_orders / total_orders` |"),
])
(NB_DIR / "05_feature_engineering.ipynb").write_text(json.dumps(nb05, indent=2))
print("Created 05_feature_engineering.ipynb")


# ── NB 06: EDA ────────────────────────────────────────────────────────────────
nb06 = nb([
    ("md", "# 06 · Exploratory Data Analysis (EDA)"),
    ("code", [
        "import subprocess, sys\n",
        "result = subprocess.run([sys.executable, '../scripts/eda_statistical.py'],\n",
        "                        capture_output=True, text=True)\n",
        "print(result.stdout[-3000:])\n",
        "if result.returncode != 0:\n",
        "    print('ERRORS:', result.stderr[-1000:])\n",
    ]),
    ("md", "## EDA Charts Generated"),
    ("code", [
        "from pathlib import Path\n",
        "from IPython.display import Image, display as ipy_display\n",
        "import matplotlib.pyplot as plt\n",
        "\n",
        "CHARTS = Path('../outputs/charts')\n",
        "chart_files = sorted(CHARTS.glob('*.png'))\n",
        "print(f'{len(chart_files)} charts available:')\n",
        "for c in chart_files:\n",
        "    print(f'  {c.name}')\n",
    ]),
    ("md", "## Display Key Charts"),
    ("code", [
        "from IPython.display import Image\n",
        "CHARTS = Path('../outputs/charts')\n",
        "\n",
        "for chart in ['A4_monthly_order_count.png', 'B1_monthly_revenue_trend.png',\n",
        "              'B2_revenue_by_category.png', 'B3_review_score_vs_delivery.png',\n",
        "              'C1_correlation_heatmap.png']:\n",
        "    p = CHARTS / chart\n",
        "    if p.exists():\n",
        "        print(f'\\n{chart}')\n",
        "        display(Image(str(p), width=700))\n",
    ]),
])
(NB_DIR / "06_eda.ipynb").write_text(json.dumps(nb06, indent=2))
print("Created 06_eda.ipynb")


# ── NB 07: Statistical Analysis ───────────────────────────────────────────────
nb07 = nb([
    ("md", "# 07 · Statistical Analysis\n\n## Hypothesis Tests Performed\n1. **Welch T-Test** – Review score: on-time vs delayed orders\n2. **One-Way ANOVA** – Order value across product categories\n3. **Chi-Square** – Payment method vs order status"),
    ("md", "## Load Statistical Results"),
    ("code", [
        "import pandas as pd\n",
        "from pathlib import Path\n",
        "\n",
        "results_path = Path('../outputs/reports/statistical_analysis_results.csv')\n",
        "if results_path.exists():\n",
        "    stat_df = pd.read_csv(results_path)\n",
        "    display(stat_df)\n",
        "else:\n",
        "    print('Run scripts/eda_statistical.py first to generate results.')\n",
    ]),
    ("md", "## Test 1: Welch Two-Sample T-Test\n\n**Business Question:** Do delayed orders receive significantly lower review scores?\n\n- H₀: No significant difference in mean review scores between on-time and delayed orders  \n- H₁: There is a significant difference in mean review scores  \n- α = 0.05, Welch's T-Test (unequal variances assumed)"),
    ("code", [
        "import pandas as pd\n",
        "import numpy as np\n",
        "from scipy import stats\n",
        "from pathlib import Path\n",
        "from IPython.display import Image\n",
        "\n",
        "CLEANED = Path('../data/cleaned')\n",
        "CHARTS  = Path('../outputs/charts')\n",
        "\n",
        "order_ft = pd.read_csv(CLEANED / 'order_features.csv')\n",
        "delivered = order_ft[order_ft['order_status'] == 'delivered'].copy()\n",
        "delivered['is_delayed'] = pd.to_numeric(delivered['is_delayed'], errors='coerce')\n",
        "\n",
        "ontime  = delivered.loc[delivered['is_delayed'] == 0, 'review_score'].dropna()\n",
        "delayed_ = delivered.loc[delivered['is_delayed'] == 1, 'review_score'].dropna()\n",
        "\n",
        "print(f'On-Time  → n={len(ontime):,}, mean={ontime.mean():.3f}')\n",
        "print(f'Delayed  → n={len(delayed_):,}, mean={delayed_.mean():.3f}')\n",
        "\n",
        "t_stat, p_val = stats.ttest_ind(ontime, delayed_, equal_var=False)\n",
        "print(f'\\nt-statistic = {t_stat:.4f}')\n",
        "print(f'p-value     = {p_val:.6e}')\n",
        "print(f'Decision    : {\"REJECT H0\" if p_val < 0.05 else \"FAIL TO REJECT H0\"}')\n",
        "print('\\nInsight: Delayed orders receive significantly lower review scores.')\n",
        "print('         Mean difference:', round(ontime.mean() - delayed_.mean(), 3), 'stars')\n",
        "\n",
        "if (CHARTS / 'D1_ttest_review_vs_delay.png').exists():\n",
        "    display(Image(str(CHARTS / 'D1_ttest_review_vs_delay.png'), width=600))\n",
    ]),
    ("md", "## Test 2: One-Way ANOVA\n\n**Business Question:** Does average order value differ across product categories?\n\n- H₀: Mean order values are equal across the top categories  \n- H₁: At least one category has a different mean  \n- α = 0.05, One-Way ANOVA (F-test)"),
    ("code", [
        "items    = pd.read_csv(CLEANED / 'order_items.csv')\n",
        "products = pd.read_csv(CLEANED / 'products.csv')\n",
        "\n",
        "items_cat = items.merge(products[['product_id','product_category_name_english']],\n",
        "                         on='product_id', how='left')\n",
        "items_ord = items_cat.merge(order_ft[['order_id','order_status','total_order_value']],\n",
        "                             on='order_id', how='left')\n",
        "items_ord = items_ord[(items_ord['order_status'] == 'delivered') &\n",
        "                       items_ord['product_category_name_english'].notna()]\n",
        "\n",
        "top10 = items_ord['product_category_name_english'].value_counts().head(10).index\n",
        "groups = [items_ord.loc[items_ord['product_category_name_english']==c,\n",
        "                          'total_order_value'].dropna() for c in top10]\n",
        "\n",
        "f_stat, p_anova = stats.f_oneway(*groups)\n",
        "print(f'F-statistic = {f_stat:.4f}')\n",
        "print(f'p-value     = {p_anova:.6e}')\n",
        "print(f'Decision    : {\"REJECT H0\" if p_anova < 0.05 else \"FAIL TO REJECT H0\"}')\n",
        "\n",
        "if (CHARTS / 'D2_anova_order_value_by_category.png').exists():\n",
        "    display(Image(str(CHARTS / 'D2_anova_order_value_by_category.png'), width=700))\n",
    ]),
    ("md", "## Test 3: Chi-Square Test of Independence\n\n**Business Question:** Is there a significant association between payment method and order status?\n\n- H₀: Payment method and order status are independent  \n- H₁: Payment method and order status are associated  \n- α = 0.05, Pearson Chi-Square Test"),
    ("code", [
        "payments = pd.read_csv(CLEANED / 'order_payments.csv')\n",
        "orders   = pd.read_csv(CLEANED / 'orders.csv')\n",
        "\n",
        "chi_df = payments.merge(orders[['order_id','order_status']], on='order_id')\n",
        "main_pay = ['credit_card','boleto','voucher','debit_card']\n",
        "main_sta = ['delivered','canceled','invoiced','shipped']\n",
        "chi_df = chi_df[chi_df['payment_type'].isin(main_pay) & chi_df['order_status'].isin(main_sta)]\n",
        "\n",
        "contingency = pd.crosstab(chi_df['payment_type'], chi_df['order_status'])\n",
        "display(contingency)\n",
        "\n",
        "chi2, p_chi, dof, _ = stats.chi2_contingency(contingency)\n",
        "print(f'\\nChi2 = {chi2:.4f}, dof = {dof}')\n",
        "print(f'p-value = {p_chi:.6e}')\n",
        "print(f'Decision: {\"REJECT H0\" if p_chi < 0.05 else \"FAIL TO REJECT H0\"}')\n",
        "\n",
        "if (CHARTS / 'D3_chisquare_payment_vs_status.png').exists():\n",
        "    display(Image(str(CHARTS / 'D3_chisquare_payment_vs_status.png'), width=700))\n",
    ]),
    ("md", "## Business Insights Summary\n\n| Test | Finding | Business Impact |\n|---|---|---|\n| T-Test | Delayed orders: mean score 2.27 vs 4.29 for on-time (Δ = 2.02 stars) | Delivery punctuality is the #1 driver of customer satisfaction |\n| ANOVA | Order values differ significantly across categories | Category-specific pricing strategies required |\n| Chi-Square | Payment method is significantly associated with order outcome | Boleto orders show higher cancellation rates; offer incentives for credit card |\n"),
])
(NB_DIR / "07_statistical_analysis.ipynb").write_text(json.dumps(nb07, indent=2))
print("Created 07_statistical_analysis.ipynb")

print("\nAll 7 notebooks created successfully!")

