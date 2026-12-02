-- ============================================================
-- Cart2Insights: SQL Analysis Queries
-- ============================================================
USE cart2insights;

-- ============================================================
-- SECTION 1: BUSINESS OVERVIEW KPIs
-- ============================================================

-- Q1: Overall KPIs
SELECT
    COUNT(DISTINCT o.order_id)                                    AS total_orders,
    COUNT(DISTINCT o.customer_id)                                 AS total_customers,
    COUNT(DISTINCT oi.seller_id)                                  AS total_sellers,
    ROUND(SUM(oi.price + oi.freight_value), 2)                   AS total_revenue,
    ROUND(AVG(order_total.order_value), 2)                        AS avg_order_value,
    ROUND(AVG(r.review_score), 2)                                 AS avg_review_score
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN (
    SELECT order_id, SUM(price + freight_value) AS order_value
    FROM order_items
    GROUP BY order_id
) order_total ON o.order_id = order_total.order_id
LEFT JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered';

-- ============================================================
-- SECTION 2: SALES ANALYSIS
-- ============================================================

-- Q2: Monthly Revenue Trend
SELECT
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS year_month,
    COUNT(DISTINCT o.order_id)                        AS orders_count,
    ROUND(SUM(oi.price + oi.freight_value), 2)        AS monthly_revenue
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY year_month
ORDER BY year_month;

-- Q3: Revenue by Product Category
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
LIMIT 20;

-- Q4: Top 10 Best-Selling Products
SELECT
    p.product_id,
    COALESCE(p.product_category_name_english, 'Unknown') AS category,
    COUNT(oi.order_id)                                    AS times_ordered,
    ROUND(SUM(oi.price), 2)                              AS total_revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.product_id, category
ORDER BY times_ordered DESC
LIMIT 10;

-- Q5: Revenue by Customer State
SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id)                 AS orders_count,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS total_revenue
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY total_revenue DESC;

-- ============================================================
-- SECTION 3: CUSTOMER ANALYSIS
-- ============================================================

-- Q6: Customer Lifetime Value (top 20)
SELECT
    c.customer_unique_id,
    c.customer_state,
    COUNT(DISTINCT o.order_id)                 AS total_orders,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS lifetime_value,
    ROUND(AVG(oi.price + oi.freight_value), 2) AS avg_order_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id, c.customer_state
ORDER BY lifetime_value DESC
LIMIT 20;

-- Q7: Repeat vs New Customers
SELECT
    CASE WHEN order_count > 1 THEN 'Repeat' ELSE 'New' END AS customer_type,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2)       AS pct
FROM (
    SELECT customer_unique_id, COUNT(DISTINCT o.order_id) AS order_count
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY customer_unique_id
) sub
GROUP BY customer_type;

-- Q8: Customer Distribution by State
SELECT
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS unique_customers
FROM customers
GROUP BY customer_state
ORDER BY unique_customers DESC;

-- ============================================================
-- SECTION 4: SELLER & PRODUCT ANALYSIS
-- ============================================================

-- Q9: Top 20 Sellers by Revenue
SELECT
    s.seller_id,
    s.seller_state,
    COUNT(DISTINCT oi.order_id)                AS orders_served,
    ROUND(SUM(oi.price), 2)                    AS seller_revenue,
    ROUND(AVG(r.review_score), 2)              AS avg_rating
FROM sellers s
JOIN order_items oi ON s.seller_id = oi.seller_id
JOIN orders o       ON oi.order_id = o.order_id
LEFT JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY s.seller_id, s.seller_state
ORDER BY seller_revenue DESC
LIMIT 20;

-- Q10: Seller Performance Segments (CTE + Window)
WITH seller_stats AS (
    SELECT
        s.seller_id,
        COUNT(DISTINCT oi.order_id)   AS order_count,
        ROUND(SUM(oi.price), 2)       AS revenue,
        ROUND(AVG(r.review_score), 2) AS avg_score
    FROM sellers s
    JOIN order_items oi ON s.seller_id = oi.seller_id
    JOIN orders o       ON oi.order_id = o.order_id
    LEFT JOIN order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY s.seller_id
),
ranked AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY revenue DESC) AS revenue_quartile
    FROM seller_stats
)
SELECT
    revenue_quartile,
    COUNT(*)              AS seller_count,
    ROUND(AVG(revenue),2) AS avg_revenue,
    ROUND(AVG(avg_score),2) AS avg_rating
FROM ranked
GROUP BY revenue_quartile
ORDER BY revenue_quartile;

-- ============================================================
-- SECTION 5: DELIVERY ANALYSIS
-- ============================================================

-- Q11: Average Delivery Days by State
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

-- Q12: On-Time vs Delayed Overview
SELECT
    CASE WHEN is_delayed = 1 THEN 'Delayed' ELSE 'On-Time' END AS delivery_status,
    COUNT(*)                                                      AS orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2)            AS pct
FROM orders
WHERE order_status = 'delivered' AND delivery_days IS NOT NULL
GROUP BY delivery_status;

-- Q13: Delivery Delay vs Review Score
SELECT
    CASE WHEN is_delayed = 1 THEN 'Delayed' ELSE 'On-Time' END AS delivery_status,
    ROUND(AVG(r.review_score), 3)                               AS avg_review_score,
    COUNT(*)                                                     AS orders
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered' AND o.delivery_days IS NOT NULL
GROUP BY delivery_status;

-- ============================================================
-- SECTION 6: PAYMENT ANALYSIS
-- ============================================================

-- Q14: Payment Method Distribution
SELECT
    payment_type,
    COUNT(*)                                               AS transactions,
    ROUND(SUM(payment_value), 2)                          AS total_value,
    ROUND(AVG(payment_value), 2)                          AS avg_value,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2)     AS pct_transactions
FROM order_payments
GROUP BY payment_type
ORDER BY transactions DESC;

-- Q15: Payment Type vs Order Status (for Chi-Square)
SELECT
    p.payment_type,
    o.order_status,
    COUNT(*) AS cnt
FROM order_payments p
JOIN orders o ON p.order_id = o.order_id
GROUP BY p.payment_type, o.order_status
ORDER BY p.payment_type, o.order_status;

-- ============================================================
-- SECTION 7: REVIEW ANALYSIS
-- ============================================================

-- Q16: Review Score Distribution
SELECT
    review_score,
    COUNT(*) AS reviews,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2) AS pct
FROM order_reviews
GROUP BY review_score
ORDER BY review_score;

-- Q17: Average Review by Category
SELECT
    COALESCE(p.product_category_name_english, 'Unknown') AS category,
    ROUND(AVG(r.review_score), 2)                         AS avg_score,
    COUNT(r.review_id)                                    AS review_count
FROM order_reviews r
JOIN orders o       ON r.order_id = o.order_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p     ON oi.product_id = p.product_id
GROUP BY category
HAVING review_count >= 50
ORDER BY avg_score DESC
LIMIT 20;

-- ============================================================
-- SECTION 8: ADVANCED – WINDOW FUNCTIONS & CTEs
-- ============================================================

-- Q18: Running Total Revenue (Monthly)
SELECT
    year_month,
    monthly_revenue,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY year_month
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS running_total
FROM (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS year_month,
        ROUND(SUM(oi.price + oi.freight_value), 2)        AS monthly_revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY year_month
) m
ORDER BY year_month;

-- Q19: Order Value Percentile Ranking
SELECT
    order_id,
    order_value,
    ROUND(PERCENT_RANK() OVER (ORDER BY order_value), 4) AS percentile_rank
FROM (
    SELECT order_id, ROUND(SUM(price + freight_value), 2) AS order_value
    FROM order_items
    GROUP BY order_id
) t
ORDER BY order_value DESC
LIMIT 20;

-- Q20: Category Revenue with Rank
SELECT
    category,
    total_revenue,
    RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank
FROM (
    SELECT
        COALESCE(p.product_category_name_english, 'Unknown') AS category,
        ROUND(SUM(oi.price), 2)                               AS total_revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    GROUP BY category
) cat_rev;

