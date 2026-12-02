"""
Cart2Insights – EDA & Statistical Analysis
==========================================
Performs complete EDA + 3 statistical tests on cleaned/feature data.
Run: python scripts/eda_statistical.py  (or via Notebooks 06-07)
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # non-interactive backend for scripts
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
CLEANED_DIR = Path(__file__).parent.parent / "data" / "cleaned"
CHARTS_DIR  = Path(__file__).parent.parent / "outputs" / "charts"
REPORTS_DIR = Path(__file__).parent.parent / "outputs" / "reports"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ─── Style ────────────────────────────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    "figure.dpi": 120,
    "figure.figsize": (10, 6),
    "font.size": 11,
})
ALPHA = 0.05  # significance level


def save_fig(name: str):
    out = CHARTS_DIR / name
    plt.tight_layout()
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"  → Saved chart: {out.name}")


def load(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(CLEANED_DIR / name, **kw)


# ─── Load data ────────────────────────────────────────────────────────────────
print("Loading data …")
orders    = pd.read_csv(CLEANED_DIR / "orders.csv",         parse_dates=["order_purchase_timestamp"])
items     = load("order_items.csv")
payments  = load("order_payments.csv")
reviews   = load("order_reviews.csv")
products  = load("products.csv")
customers = load("customers.csv")
sellers   = load("sellers.csv")
order_ft  = load("order_features.csv",   parse_dates=["order_purchase_timestamp"])
cust_ft   = load("customer_features.csv")
seller_ft = load("seller_features.csv")
cat_ft    = load("category_features.csv")

delivered = order_ft[order_ft["order_status"] == "delivered"].copy()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION A – UNIVARIATE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Univariate Analysis ──────────────────────────────")

# A1: Order value distribution
fig, ax = plt.subplots()
vals = delivered["total_order_value"].dropna()
ax.hist(vals[vals < vals.quantile(0.99)], bins=60, color="steelblue", edgecolor="white")
ax.set_title("Order Value Distribution (Delivered Orders, 99th pct cap)")
ax.set_xlabel("Total Order Value (BRL)")
ax.set_ylabel("Frequency")
save_fig("A1_order_value_distribution.png")

# A2: Review score distribution
fig, ax = plt.subplots(figsize=(8, 5))
score_counts = reviews["review_score"].value_counts().sort_index()
bars = ax.bar(score_counts.index, score_counts.values, color=sns.color_palette("RdYlGn", 5))
ax.set_title("Review Score Distribution")
ax.set_xlabel("Review Score")
ax.set_ylabel("Number of Reviews")
for bar, val in zip(bars, score_counts.values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 200,
            f"{val:,}", ha="center", fontsize=10)
save_fig("A2_review_score_distribution.png")

# A3: Delivery days distribution
fig, ax = plt.subplots()
dd = delivered["delivery_days"].dropna()
ax.hist(dd[dd < dd.quantile(0.99)], bins=50, color="darkorange", edgecolor="white")
ax.axvline(dd.median(), color="red", ls="--", label=f"Median {dd.median():.1f} d")
ax.set_title("Delivery Days Distribution")
ax.set_xlabel("Delivery Days")
ax.set_ylabel("Frequency")
ax.legend()
save_fig("A3_delivery_days_distribution.png")

# A4: Order count per month
monthly = (
    delivered.groupby("purchase_month")
             .size()
             .reset_index(name="orders")
             .sort_values("purchase_month")
)
fig, ax = plt.subplots(figsize=(14, 5))
ax.plot(monthly["purchase_month"], monthly["orders"], marker="o", color="steelblue")
ax.set_title("Monthly Order Count (Delivered Orders)")
ax.set_xlabel("Month")
ax.set_ylabel("Orders")
ax.tick_params(axis="x", rotation=45)
save_fig("A4_monthly_order_count.png")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION B – BIVARIATE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Bivariate Analysis ───────────────────────────────")

# B1: Monthly Revenue Trend
monthly_rev = (
    delivered.groupby("purchase_month")["total_order_value"]
             .sum()
             .reset_index(name="revenue")
             .sort_values("purchase_month")
)
fig, ax = plt.subplots(figsize=(14, 5))
ax.fill_between(monthly_rev["purchase_month"], monthly_rev["revenue"],
                alpha=0.25, color="steelblue")
ax.plot(monthly_rev["purchase_month"], monthly_rev["revenue"],
        marker="o", color="steelblue", linewidth=2)
ax.set_title("Monthly Revenue Trend (Delivered Orders)")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (BRL)")
ax.tick_params(axis="x", rotation=45)
save_fig("B1_monthly_revenue_trend.png")

# B2: Top 15 categories by revenue
top_cat = cat_ft.dropna(subset=["category"]).nlargest(15, "total_revenue")
fig, ax = plt.subplots(figsize=(10, 7))
bars = ax.barh(top_cat["category"], top_cat["total_revenue"], color="steelblue")
ax.set_title("Top 15 Categories by Revenue (BRL)")
ax.set_xlabel("Total Revenue (BRL)")
ax.invert_yaxis()
save_fig("B2_revenue_by_category.png")

# B3: Delivery delay vs review score (box plot)
# delivered already has review_score from order_features; use it directly
rev_del = delivered.copy()
rev_del["is_delayed"] = pd.to_numeric(rev_del["is_delayed"], errors="coerce")
rev_del["delivery_status"] = rev_del["is_delayed"].map({1:"Delayed", 0:"On-Time"})
rev_del = rev_del.dropna(subset=["delivery_status","review_score"])
fig, ax = plt.subplots(figsize=(8, 6))
sns.boxplot(data=rev_del, x="delivery_status", y="review_score",
            palette={"On-Time":"#2ecc71","Delayed":"#e74c3c"}, ax=ax)
ax.set_title("Review Score by Delivery Status")
ax.set_xlabel("Delivery Status")
ax.set_ylabel("Review Score")
save_fig("B3_review_score_vs_delivery.png")

# B4: Payment method distribution
pay_summary = (
    payments.groupby("payment_type")
            .agg(count=("order_id","count"), total=("payment_value","sum"))
            .reset_index()
)
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].pie(pay_summary["count"], labels=pay_summary["payment_type"],
            autopct="%1.1f%%", startangle=90,
            colors=sns.color_palette("pastel"))
axes[0].set_title("Payment Method (by Count)")
axes[1].pie(pay_summary["total"], labels=pay_summary["payment_type"],
            autopct="%1.1f%%", startangle=90,
            colors=sns.color_palette("muted"))
axes[1].set_title("Payment Method (by Value)")
save_fig("B4_payment_method_distribution.png")

# B5: Customer spending vs order frequency
fig, ax = plt.subplots(figsize=(9, 6))
sample = cust_ft.query("total_orders < 15 and total_spending < 20000").sample(
    min(3000, len(cust_ft)), random_state=42)
sc = ax.scatter(sample["total_orders"], sample["total_spending"],
                alpha=0.4, c=sample["avg_review"], cmap="RdYlGn",
                vmin=1, vmax=5, s=20)
plt.colorbar(sc, ax=ax, label="Avg Review Score")
ax.set_title("Customer Spending vs Order Frequency")
ax.set_xlabel("Number of Orders")
ax.set_ylabel("Total Spending (BRL)")
save_fig("B5_customer_spending_vs_frequency.png")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION C – MULTIVARIATE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Multivariate Analysis ────────────────────────────")

# C1: Correlation heatmap
num_cols = ["total_order_value", "delivery_days", "delay_days",
            "review_score", "item_count", "installments"]
avail    = [c for c in num_cols if c in delivered.columns]
corr     = delivered[avail].corr()
fig, ax  = plt.subplots(figsize=(9, 7))
mask     = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap="coolwarm",
            vmin=-1, vmax=1, linewidths=0.5, ax=ax)
ax.set_title("Correlation Heatmap – Order Features")
save_fig("C1_correlation_heatmap.png")

# C2: Top sellers – revenue vs avg review (bubble chart)
top_sellers = seller_ft.nlargest(30, "total_revenue")
fig, ax = plt.subplots(figsize=(10, 7))
sc = ax.scatter(top_sellers["total_orders"], top_sellers["total_revenue"],
                s=top_sellers["total_items"]*3,
                c=top_sellers["avg_review"], cmap="RdYlGn",
                vmin=1, vmax=5, alpha=0.7, edgecolors="grey")
plt.colorbar(sc, ax=ax, label="Avg Review Score")
ax.set_title("Top 30 Sellers: Revenue vs Orders (bubble=item count, color=rating)")
ax.set_xlabel("Total Orders Served")
ax.set_ylabel("Total Revenue (BRL)")
save_fig("C2_seller_performance_bubble.png")

# C3: Delivery days by customer state (top 10)
top10_states = (
    delivered.merge(customers[["customer_id","customer_state"]], on="customer_id")
             .groupby("customer_state")["delivery_days"]
             .agg(["mean","count"])
             .query("count >= 100")
             .nlargest(10, "mean")
             .reset_index()
)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(top10_states["customer_state"], top10_states["mean"],
              color="tomato", edgecolor="white")
ax.set_title("Top 10 States with Highest Average Delivery Days")
ax.set_xlabel("Customer State")
ax.set_ylabel("Avg Delivery Days")
for bar, val in zip(bars, top10_states["mean"]):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
            f"{val:.1f}", ha="center", fontsize=9)
save_fig("C3_delivery_days_by_state.png")

# C4: Category review score heatmap-style bar
cat_review = (
    cat_ft.dropna(subset=["category"])
          .query("total_orders >= 50")
          .sort_values("avg_review", ascending=False)
          .head(20)
)
fig, ax = plt.subplots(figsize=(10, 7))
colors = sns.color_palette("RdYlGn", len(cat_review))
ax.barh(cat_review["category"], cat_review["avg_review"], color=colors)
ax.set_xlim(0, 5)
ax.set_title("Average Review Score by Category (min 50 orders)")
ax.set_xlabel("Average Review Score")
ax.invert_yaxis()
save_fig("C4_avg_review_by_category.png")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION D – STATISTICAL TESTS
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Statistical Analysis ─────────────────────────────")

results = []

# ── TEST 1: Independent T-Test (Delivery delay vs review score) ───────────────
print("\n[TEST 1] Independent T-Test: Review Score by Delivery Status")
test1_df = rev_del.dropna(subset=["delivery_status","review_score"])
ontime  = test1_df.loc[test1_df["delivery_status"]=="On-Time",  "review_score"]
delayed = test1_df.loc[test1_df["delivery_status"]=="Delayed", "review_score"]

print(f"  On-Time  → n={len(ontime):,}, mean={ontime.mean():.3f}, std={ontime.std():.3f}")
print(f"  Delayed  → n={len(delayed):,}, mean={delayed.mean():.3f}, std={delayed.std():.3f}")

t_stat, p_val = stats.ttest_ind(ontime, delayed, equal_var=False)
print(f"  Welch t-statistic = {t_stat:.4f}, p-value = {p_val:.6e}")
sig = "REJECT H0" if p_val < ALPHA else "FAIL TO REJECT H0"
print(f"  Decision (α=0.05): {sig}")

results.append({
    "Test": "Welch T-Test",
    "Business Question": "Do delayed orders get lower review scores?",
    "H0": "No difference in mean review scores",
    "H1": "Significant difference in mean review scores",
    "Statistic": round(t_stat, 4),
    "p-value": round(p_val, 8),
    "Alpha": ALPHA,
    "Decision": sig,
    "Mean Group 1 (On-Time)": round(ontime.mean(), 4),
    "Mean Group 2 (Delayed)": round(delayed.mean(), 4),
    "Business Insight": (
        "Delayed orders receive significantly lower review scores. "
        "Improving delivery punctuality will directly raise customer satisfaction."
    ) if p_val < ALPHA else "No statistically significant difference found.",
})

# Visualise
fig, ax = plt.subplots(figsize=(8, 5))
bp = ax.boxplot([ontime, delayed],
                tick_labels=["On-Time", "Delayed"],
                patch_artist=True,
                boxprops=dict(facecolor="lightgreen", color="grey"),
                medianprops=dict(color="red", linewidth=2))
ax.set_title(f"T-Test: Review Score by Delivery Status\nt={t_stat:.2f}, p={p_val:.2e}")
ax.set_ylabel("Review Score")
save_fig("D1_ttest_review_vs_delay.png")


# ── TEST 2: One-Way ANOVA (Order value across categories) ────────────────────
print("\n[TEST 2] One-Way ANOVA: Order Value Across Product Categories")
items_w_cat = items.merge(
    products[["product_id","product_category_name_english"]], on="product_id", how="left"
).merge(order_ft[["order_id","total_order_value","order_status"]], on="order_id", how="left")

items_w_cat = items_w_cat[
    (items_w_cat["order_status"] == "delivered") &
    items_w_cat["product_category_name_english"].notna()
].copy()

# Top 10 categories by count for ANOVA
top10 = (items_w_cat["product_category_name_english"]
         .value_counts()
         .head(10)
         .index.tolist())

groups = [
    items_w_cat.loc[items_w_cat["product_category_name_english"]==cat, "total_order_value"].dropna()
    for cat in top10
]

f_stat, p_anova = stats.f_oneway(*groups)
print(f"  Categories tested: {top10[:5]} …")
print(f"  F-statistic = {f_stat:.4f}, p-value = {p_anova:.6e}")
sig2 = "REJECT H0" if p_anova < ALPHA else "FAIL TO REJECT H0"
print(f"  Decision (α=0.05): {sig2}")

results.append({
    "Test": "One-Way ANOVA",
    "Business Question": "Does avg order value differ across product categories?",
    "H0": "Mean order values are equal across categories",
    "H1": "At least one category has a different mean",
    "Statistic": round(f_stat, 4),
    "p-value": round(p_anova, 8),
    "Alpha": ALPHA,
    "Decision": sig2,
    "Mean Group 1 (On-Time)": "N/A",
    "Mean Group 2 (Delayed)": "N/A",
    "Business Insight": (
        "Order values differ significantly across product categories. "
        "Premium categories can be targeted with higher-value promotions."
    ) if p_anova < ALPHA else "No statistically significant difference found.",
})

# Visualise
grp_means = [(top10[i], g.mean()) for i, g in enumerate(groups)]
grp_df    = pd.DataFrame(grp_means, columns=["category","mean_order_value"]).sort_values("mean_order_value", ascending=False)
fig, ax   = plt.subplots(figsize=(11, 6))
ax.barh(grp_df["category"], grp_df["mean_order_value"], color="steelblue")
ax.set_title(f"ANOVA: Mean Order Value by Category\nF={f_stat:.2f}, p={p_anova:.2e}")
ax.set_xlabel("Mean Order Value (BRL)")
ax.invert_yaxis()
save_fig("D2_anova_order_value_by_category.png")


# ── TEST 3: Chi-Square (Payment method vs Order status) ───────────────────────
print("\n[TEST 3] Chi-Square: Payment Method vs Order Status")
chi_df = payments.merge(orders[["order_id","order_status"]], on="order_id", how="left")
# Focus on main payment types and statuses
main_pay = ["credit_card","boleto","voucher","debit_card"]
main_sta = ["delivered","canceled","invoiced","shipped"]
chi_df   = chi_df[chi_df["payment_type"].isin(main_pay) &
                  chi_df["order_status"].isin(main_sta)].copy()

contingency = pd.crosstab(chi_df["payment_type"], chi_df["order_status"])
print(f"  Contingency table:\n{contingency}\n")
chi2, p_chi, dof, expected = stats.chi2_contingency(contingency)
print(f"  Chi2 = {chi2:.4f}, dof = {dof}, p-value = {p_chi:.6e}")
sig3 = "REJECT H0" if p_chi < ALPHA else "FAIL TO REJECT H0"
print(f"  Decision (α=0.05): {sig3}")

results.append({
    "Test": "Chi-Square Test",
    "Business Question": "Is there an association between payment method and order status?",
    "H0": "Payment method and order status are independent",
    "H1": "Payment method and order status are associated",
    "Statistic": round(chi2, 4),
    "p-value": round(p_chi, 8),
    "Alpha": ALPHA,
    "Decision": sig3,
    "Mean Group 1 (On-Time)": "N/A",
    "Mean Group 2 (Delayed)": "N/A",
    "Business Insight": (
        "Payment method is significantly associated with order status. "
        "Boleto payments may carry higher cancellation risk."
    ) if p_chi < ALPHA else "No statistically significant association found.",
})

# Visualise
contingency_pct = contingency.div(contingency.sum(axis=1), axis=0)
fig, ax = plt.subplots(figsize=(10, 6))
contingency_pct.plot(kind="bar", stacked=True, colormap="Set2", ax=ax)
ax.set_title(f"Chi-Square: Order Status by Payment Method\nχ²={chi2:.2f}, p={p_chi:.2e}")
ax.set_xlabel("Payment Type")
ax.set_ylabel("Proportion")
ax.tick_params(axis="x", rotation=30)
ax.legend(title="Order Status", bbox_to_anchor=(1,1))
save_fig("D3_chisquare_payment_vs_status.png")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION E – EXPORT STATISTICAL REPORT
# ══════════════════════════════════════════════════════════════════════════════
stat_report = pd.DataFrame(results)
stat_report.to_csv(REPORTS_DIR / "statistical_analysis_results.csv", index=False)
print(f"\n  Statistical report saved → outputs/reports/statistical_analysis_results.csv")


print("\n── EDA & Statistical Analysis Complete ──────────────")
print(f"   Charts saved to:  outputs/charts/  ({len(list(CHARTS_DIR.glob('*.png')))} files)")
print(f"   Reports saved to: outputs/reports/")
