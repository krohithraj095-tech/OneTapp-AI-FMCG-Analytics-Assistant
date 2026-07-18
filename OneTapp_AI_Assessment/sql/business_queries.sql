-- =============================================================================
-- Business Analytics Queries - FMCG Beverage Sales
-- OneTapp Consulting AI Engineer Assessment
-- Each query maps to a supported business intent in the AI Assistant
-- =============================================================================

-- 1. Top Products by Revenue
SELECT
    product,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(margin_pct), 2) AS avg_margin_pct
FROM sales_fact
GROUP BY product
ORDER BY total_revenue DESC
LIMIT 10;

-- 2. Top Regions by Revenue
SELECT
    region,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit
FROM sales_fact
GROUP BY region
ORDER BY total_revenue DESC;

-- 3. Revenue by Promotion (Yes/No)
SELECT
    promotion,
    COUNT(*) AS transaction_count,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(units_sold), 2) AS avg_units_sold
FROM sales_fact
GROUP BY promotion
ORDER BY total_revenue DESC;

-- 4. Promotion Effectiveness (Promoted vs Non-Promoted Sales Lift)
SELECT
    promotion,
    ROUND(AVG(units_sold), 2) AS avg_units,
    ROUND(AVG(revenue), 2) AS avg_revenue,
    ROUND(AVG(discount_pct), 2) AS avg_discount
FROM sales_fact
GROUP BY promotion;

-- 5. Inventory Reduction by Product (Promotional Impact)
SELECT
    product,
    ROUND(AVG(inventory_before - inventory_after), 2) AS avg_inventory_reduction,
    ROUND(AVG(
        CASE WHEN inventory_before > 0
             THEN ((inventory_before - inventory_after) * 100.0 / inventory_before)
             ELSE 0 END
    ), 2) AS avg_reduction_pct
FROM sales_fact
WHERE promotion = 'Yes'
GROUP BY product
HAVING avg_inventory_reduction > 0
ORDER BY avg_inventory_reduction DESC;

-- 6. Monthly Sales Trend
SELECT
    month_name,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit
FROM sales_fact
GROUP BY month_name
ORDER BY
    CASE month_name
        WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
        WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
        WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
        WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
    END;

-- 7. Weekly Sales Trend
SELECT
    week_num,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales_fact
GROUP BY week_num
ORDER BY week_num;

-- 8. Category Revenue Breakdown
SELECT
    category,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(revenue) * 100.0 / (SELECT SUM(revenue) FROM sales_fact), 2) AS revenue_share_pct
FROM sales_fact
GROUP BY category
ORDER BY total_revenue DESC;

-- 9. Average Discount by Promotion Type
SELECT
    promotion_type,
    ROUND(AVG(discount_pct), 2) AS avg_discount_pct,
    COUNT(*) AS promo_count,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales_fact
WHERE promotion = 'Yes'
GROUP BY promotion_type
ORDER BY avg_discount_pct DESC;

-- 10. Highest Margin Products
SELECT
    product,
    ROUND(AVG(margin_pct), 2) AS avg_margin_pct,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales_fact
GROUP BY product
ORDER BY avg_margin_pct DESC
LIMIT 10;

-- 11. Top Campaigns by Revenue
SELECT
    campaign_name,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(discount_pct), 2) AS avg_discount
FROM sales_fact
WHERE campaign_name != 'No Campaign'
GROUP BY campaign_name
ORDER BY total_revenue DESC
LIMIT 10;

-- 12. Product Comparison (Regional Performance)
SELECT
    region,
    product,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales_fact
GROUP BY region, product
ORDER BY region, total_revenue DESC;

-- 13. Regional Comparison (North vs South)
SELECT
    region,
    SUM(units_sold) AS total_units,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(margin_pct), 2) AS avg_margin
FROM sales_fact
WHERE region IN ('North', 'South')
GROUP BY region;

-- 14. Last Month Revenue (Dynamic - uses latest month in dataset)
SELECT
    month_name,
    ROUND(SUM(revenue), 2) AS total_revenue,
    SUM(units_sold) AS total_units
FROM sales_fact
WHERE month_name = (
    SELECT month_name FROM sales_fact
    ORDER BY sale_date DESC LIMIT 1
)
GROUP BY month_name;

-- 15. Inventory Status Overview
SELECT
    region,
    ROUND(AVG(inventory_after), 2) AS avg_inventory_remaining,
    ROUND(AVG(inventory_before), 2) AS avg_inventory_before,
    ROUND(SUM(inventory_before - inventory_after), 2) AS total_inventory_consumed
FROM sales_fact
GROUP BY region
ORDER BY avg_inventory_remaining ASC;
