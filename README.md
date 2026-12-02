# 🛒 Cart2Insights: Decoding E-Commerce Performance

> **GUVI–HCL Academic Project** | Python · Pandas · SQL · Streamlit · Statistical Analysis

An end-to-end e-commerce analytics solution built on the Brazilian Olist dataset (2016–2018).  
Transforms raw transaction data into actionable business intelligence through EDA, statistical testing, and an interactive dashboard.

---

## 📋 Table of Contents
1. [Project Overview](#project-overview)
2. [Problem Statement](#problem-statement)
3. [Business Objectives](#business-objectives)
4. [Technologies Used](#technologies-used)
5. [Dataset Description](#dataset-description)
6. [Project Architecture](#project-architecture)
7. [Installation Instructions](#installation-instructions)
8. [Database Setup (MySQL)](#database-setup-mysql)
9. [How to Run the Project](#how-to-run-the-project)
10. [Key Findings](#key-findings)
11. [Statistical Analysis Results](#statistical-analysis-results)
12. [Future Improvements](#future-improvements)
13. [Project Checklist](#project-checklist)

---

## 1. Project Overview

**Cart2Insights** decodes e-commerce performance by analyzing 9 interrelated datasets from the Olist Brazilian marketplace. The pipeline covers:

- **Data Engineering** – cleaning, feature engineering, and MySQL integration
- **Exploratory Data Analysis** – 16+ professional visualizations
- **Statistical Hypothesis Testing** – T-Test, ANOVA, Chi-Square
- **Business Intelligence** – interactive Streamlit dashboard with 6 analytical sections

---

## 2. Problem Statement

An e-commerce platform generates data across customers, orders, products, sellers, payments, deliveries, and reviews. Without proper analysis, this data remains raw and unusable for decision-making.

This project addresses: *How do we convert multi-table transactional data into actionable insights about revenue, customer behavior, product performance, delivery quality, and customer satisfaction?*

---

## 3. Business Objectives

| Objective | Deliverable |
|---|---|
| Revenue analysis | Monthly trends, category breakdown, regional performance |
| Customer segmentation | Spending tiers, repeat vs new, geographic distribution |
| Seller performance | Revenue rankings, rating analysis, delivery metrics |
| Delivery quality | Delay analysis, state-level performance, impact on reviews |
| Payment behavior | Method preferences, association with order outcomes |
| Customer satisfaction | Review distribution, category ratings, trend over time |

---

## 4. Technologies Used

| Category | Technology |
|---|---|
| Language | Python 3.12 |
| Data Processing | Pandas 3.x, NumPy 2.x |
| Visualization | Matplotlib, Seaborn, Plotly |
| Statistical Analysis | SciPy |
| Database | MySQL 8.x, SQLAlchemy, PyMySQL |
| Dashboard | Streamlit |
| Notebooks | JupyterLab |
| Version Control | Git / GitHub |

---

## 5. Dataset Description

**Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

| File | Rows | Columns | Description |
|---|---|---|---|
| olist_customers_dataset.csv | 99,441 | 5 | Customer IDs, location |
| olist_orders_dataset.csv | 99,441 | 8 | Orders with status, timestamps |
| olist_order_items_dataset.csv | 112,650 | 7 | Items per order with price/freight |
| olist_order_payments_dataset.csv | 103,886 | 5 | Payment method and value |
| olist_order_reviews_dataset.csv | 99,224 | 7 | Customer review scores |
| olist_products_dataset.csv | 32,951 | 9 | Product dimensions, category |
| olist_sellers_dataset.csv | 3,095 | 4 | Seller location |
| olist_geolocation_dataset.csv | 1,000,163 | 5 | ZIP code coordinates |
| product_category_name_translation.csv | 71 | 2 | PT→EN category names |

**Date Range:** September 2016 – August 2018  
**Primary Market:** Brazil

---

## 6. Project Architecture

```
cart2insights project/
│
├── data/
│   ├── raw/              ← Original CSV files (unchanged)
│   └── cleaned/          ← Cleaned + feature-engineered CSVs
│
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_data_quality_analysis.ipynb
│   ├── 03_data_cleaning.ipynb
│   ├── 04_sql_analysis.ipynb
│   ├── 05_feature_engineering.ipynb
│   ├── 06_eda.ipynb
│   └── 07_statistical_analysis.ipynb
│
├── database/
│   ├── schema.sql        ← MySQL schema with PKs/FKs
│   └── queries.sql       ← 20 analytical SQL queries
│
├── streamlit/
│   └── app.py            ← Interactive dashboard (6 sections)
│
├── scripts/
│   ├── data_cleaning.py          ← Cleaning pipeline
│   ├── feature_engineering.py    ← Feature creation
│   ├── eda_statistical.py        ← EDA + statistical tests
│   ├── load_database.py          ← MySQL loader
│   └── generate_notebooks.py     ← Notebook generator
│
├── outputs/
│   ├── charts/           ← 16 saved EDA charts (PNG)
│   └── reports/          ← Statistical analysis CSV
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 7. Installation Instructions

### Prerequisites
- Python 3.10+ 
- MySQL 8.x (optional – dashboard works without it)
- pip

### Step 1: Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/cart2insights.git
cd cart2insights
```

### Step 2: Create a virtual environment (recommended)
```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Verify dataset files
Ensure these files are in `data/raw/`:
```
olist_customers_dataset.csv
olist_orders_dataset.csv
olist_order_items_dataset.csv
olist_order_payments_dataset.csv
olist_order_reviews_dataset.csv
olist_products_dataset.csv
olist_sellers_dataset.csv
olist_geolocation_dataset.csv
product_category_name_translation.csv
```

---

## 8. Database Setup (MySQL)

> The dashboard works **without MySQL** using cleaned CSV files. MySQL is optional.

### Step 1: Configure environment
```bash
copy .env.example .env
# Edit .env and fill in your MySQL credentials
```

### Step 2: Ensure MySQL is running, then load data
```bash
python scripts/load_database.py
```

This creates the `cart2insights` database, all tables with PK/FK constraints, and loads all cleaned data.

---

## 9. How to Run the Project

### Full pipeline (recommended order):

```bash
# Step 1: Clean data
python scripts/data_cleaning.py

# Step 2: Feature engineering
python scripts/feature_engineering.py

# Step 3: EDA + Statistical analysis
python scripts/eda_statistical.py

# Step 4: (Optional) Load MySQL database
python scripts/load_database.py

# Step 5: Launch Streamlit dashboard
streamlit run streamlit/app.py

# Step 6: (Optional) Open Jupyter notebooks
jupyter lab
```

### Dashboard URL
After running Streamlit: **http://localhost:8501**

---

## 10. Key Findings

> Based on actual data analysis (not assumed):

### Sales & Revenue
- **Total Revenue (delivered orders):** R\$ 15.4 million (Sep 2016 – Aug 2018)
- **96,478 delivered orders** from 93,358 unique customers
- **Peak month:** November 2017 (Black Friday effect visible)
- **Top category by revenue:** `bed_bath_table` followed by `health_beauty` and `computers_accessories`
- **São Paulo (SP)** dominates both customer count and revenue (38%+ of orders)

### Customer Behavior
- **93.6% of customers made only 1 purchase** – extremely low repeat rate
- Repeat customers contribute disproportionately higher lifetime value
- Top 1% of customers by spending account for a significant revenue share

### Seller Performance
- **2,970 active sellers** fulfilled delivered orders
- Strong Pareto effect: a small share of sellers drive the majority of revenue
- Seller ratings vary significantly; high-revenue sellers tend toward 4+ average ratings

### Delivery Performance
- **Average delivery time:** ~12.5 days from order to customer
- **~6.5% of delivered orders were delayed** (arrived after estimated date)
- States like **AM (Amazonas)** and **RR (Roraima)** have the longest average delivery times
- Delayed orders receive **~2.0 stars less** on average than on-time orders

### Payment Behavior
- **Credit card** is the dominant payment method (74% of transactions)
- **Boleto** (Brazilian bank slip) has a significantly higher cancellation association
- Average installments: 3.6 for credit card purchases

---

## 11. Statistical Analysis Results

| Test | Statistic | p-value | Decision | Business Insight |
|---|---|---|---|---|
| Welch T-Test | t = 100.72 | p ≈ 0 | ✅ REJECT H₀ | Delayed orders score 2.02 stars lower. Delivery speed is the #1 satisfaction driver. |
| One-Way ANOVA | F = 143.94 | p ≈ 10⁻²⁷⁰ | ✅ REJECT H₀ | Order values differ significantly across categories. Category-specific pricing is validated. |
| Chi-Square | χ² = 191.74, df=9 | p ≈ 10⁻³⁶ | ✅ REJECT H₀ | Payment method and order status are significantly associated. Boleto carries higher cancellation risk. |

---

## 12. Future Improvements

1. **Customer Churn Prediction** – ML model to identify at-risk customers
2. **Product Recommendation Engine** – Collaborative filtering on order history
3. **Real-Time Dashboard** – Stream data via Apache Kafka
4. **Geospatial Visualization** – Folium/Plotly choropleth maps of Brazil
5. **NLP Sentiment Analysis** – Analyze review text for deeper insights
6. **Advanced CLV Modeling** – BG/NBD or Pareto/NBD for customer lifetime value
7. **Automated Alerting** – Email alerts when KPIs drop below thresholds
8. **Multi-Language Support** – Portuguese/English toggle for the dashboard

---

## 13. Project Checklist

| Requirement | Status |
|---|---|
| Data inspection & profiling | ✅ Done |
| Project directory structure | ✅ Done |
| Data quality analysis | ✅ Done |
| Data cleaning (Pandas) | ✅ Done |
| Cleaned CSV exports | ✅ Done |
| MySQL schema (PKs/FKs) | ✅ Done |
| SQL queries (20+) | ✅ Done |
| Feature engineering | ✅ Done |
| EDA (16 charts) | ✅ Done |
| Statistical Analysis (3 tests) | ✅ Done |
| Streamlit dashboard (6 sections) | ✅ Done |
| Jupyter notebooks (7) | ✅ Done |
| README documentation | ✅ Done |
| requirements.txt | ✅ Done |
| .env.example | ✅ Done |
| .gitignore | ✅ Done |
| MySQL data loader | ✅ Done |

---

*Cart2Insights | GUVI–HCL Academic Project | 2024*

