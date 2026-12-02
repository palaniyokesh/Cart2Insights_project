"""
Cart2Insights - Streamlit SQL Queries Module
Contains SQL query definitions used throughout the dashboard and reporting views.
"""

# Overall Overview KPIs
KPI_OVERVIEW_QUERY = """
SELECT
    COUNT(DISTINCT o.order_id)                                    AS total_orders,
    COUNT(DISTINCT o.customer_id)                                 AS total_customers,
    COUNT(DISTINCT oi.seller_id)                                  AS total_sellers,
    ROUND(SUM(oi.price + oi.freight_value), 2)                   AS total_revenue,
    ROUND(AVG(oi.price + oi.freight_value), 2)                   AS avg_order_value,
    ROUND(AVG(r.review_score), 2)                                 AS avg_review_score
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
LEFT JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered';
"""

# Monthly Sales Trend
MONTHLY_SALES_QUERY = """
SELECT
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS year_month,
    COUNT(DISTINCT o.order_id)                        AS orders_count,
    ROUND(SUM(oi.price + oi.freight_value), 2)        AS monthly_revenue
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY year_month
ORDER BY year_month;
"""

# Top Categories by Revenue
TOP_CATEGORIES_QUERY = """
SELECT
    COALESCE(p.product_category_name_english, 'Unknown') AS category,
    COUNT(DISTINCT o.order_id)                             AS orders_count,
    ROUND(SUM(oi.price), 2)                               AS total_revenue,
    ROUND(AVG(oi.price), 2)                               AS avg_price
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
WHERE o.order_status = 'delivered'
GROUP BY category
ORDER BY total_revenue DESC
LIMIT 15;
"""

# Delivery Performance by State
DELIVERY_PERFORMANCE_QUERY = """
SELECT
    c.customer_state,
    COUNT(o.order_id)             AS delivered_orders,
    ROUND(AVG(o.delivery_days),1) AS avg_delivery_days,
    ROUND(AVG(o.delay_days),1)    AS avg_delay_days,
    SUM(o.is_delayed)             AS delayed_count,
    ROUND(100.0 * SUM(o.is_delayed) / COUNT(*), 1) AS delay_pct
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
  AND o.delivery_days IS NOT NULL
GROUP BY c.customer_state
ORDER BY avg_delivery_days DESC;
"""

# Payment Methods Distribution
PAYMENT_METHODS_QUERY = """
SELECT
    payment_type,
    COUNT(*)                                               AS transactions,
    ROUND(SUM(payment_value), 2)                          AS total_value,
    ROUND(AVG(payment_value), 2)                          AS avg_value,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2)     AS pct_transactions
FROM order_payments
GROUP BY payment_type
ORDER BY transactions DESC;
"""
