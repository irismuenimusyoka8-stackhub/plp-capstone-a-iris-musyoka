-- ============================================================================
-- PesaPap / Duka Electronics Retail Capstone (Track A) - SQL Analysis Queries
-- Database: duka_retail.db (tables: customers, products, orders)
-- ============================================================================

-- Q1: Net revenue, gross profit, and margin by region and acquisition channel (JOIN + GROUP BY)
SELECT
    c.region,
    c.acquisition_channel,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.quantity) AS total_units,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS gross_profit,
    ROUND(SUM(o.gross_profit) * 100.0 / NULLIF(SUM(o.net_revenue), 0), 2) AS gross_margin_pct
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'Completed'
GROUP BY c.region, c.acquisition_channel
ORDER BY net_revenue DESC;

-- Q2: High-performing categories with at least 800 completed units and positive margin (JOIN + GROUP BY + HAVING)
SELECT
    p.category,
    COUNT(DISTINCT o.order_id) AS completed_orders,
    SUM(o.quantity) AS units_sold,
    ROUND(AVG(o.discount_pct) * 100.0, 2) AS avg_discount_pct,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS gross_profit
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.order_status = 'Completed'
GROUP BY p.category
HAVING SUM(o.quantity) >= 800 AND SUM(o.gross_profit) > 0
ORDER BY gross_profit DESC;

-- Q3: Monthly net revenue trend, month-over-month (MoM) growth, and cumulative share (Window functions: LAG & SUM OVER)
WITH monthly_rev AS (
    SELECT
        strftime('%Y-%m', order_date) AS order_month,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(gross_profit), 2) AS gross_profit
    FROM orders
    WHERE order_status = 'Completed'
    GROUP BY strftime('%Y-%m', order_date)
)
SELECT
    order_month,
    net_revenue,
    gross_profit,
    LAG(net_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY order_month)) * 100.0 /
        NULLIF(LAG(net_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(net_revenue) OVER (ORDER BY order_month) * 100.0 /
        NULLIF(SUM(net_revenue) OVER (), 0),
        2
    ) AS cumulative_revenue_share_pct
FROM monthly_rev
ORDER BY order_month;

-- Q4: Top 3 products by net revenue within each product category (Window function: DENSE_RANK OVER PARTITION BY)
WITH product_perf AS (
    SELECT
        p.category,
        p.product_id,
        p.product_name,
        SUM(o.quantity) AS units_sold,
        ROUND(SUM(o.net_revenue), 2) AS net_revenue
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    WHERE o.order_status = 'Completed'
    GROUP BY p.category, p.product_id, p.product_name
),
ranked_products AS (
    SELECT
        *,
        DENSE_RANK() OVER (PARTITION BY category ORDER BY net_revenue DESC) AS category_rank
    FROM product_perf
)
SELECT
    category,
    category_rank,
    product_id,
    product_name,
    units_sold,
    net_revenue
FROM ranked_products
WHERE category_rank <= 3
ORDER BY category, category_rank;

-- Q5: Customer order frequency and lifetime net spend for repeat/high-value targeting (JOIN + GROUP BY + HAVING)
SELECT
    c.customer_token,
    c.region,
    c.acquisition_channel,
    COUNT(DISTINCT o.order_id) AS completed_orders,
    SUM(o.quantity) AS total_units,
    ROUND(SUM(o.net_revenue), 2) AS lifetime_net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS lifetime_gross_profit
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'Completed'
GROUP BY c.customer_token, c.region, c.acquisition_channel
HAVING COUNT(DISTINCT o.order_id) >= 3
ORDER BY lifetime_net_revenue DESC
LIMIT 25;

-- Q6: Return and cancellation rate by product category (JOIN + GROUP BY + conditional aggregation)
SELECT
    p.category,
    COUNT(*) AS total_order_lines,
    SUM(CASE WHEN o.order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_lines,
    SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_lines,
    ROUND(
        SUM(CASE WHEN o.order_status IN ('Returned', 'Cancelled') THEN 1 ELSE 0 END) * 100.0 /
        NULLIF(COUNT(*), 0),
        2
    ) AS non_completion_rate_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.category
ORDER BY non_completion_rate_pct DESC;
