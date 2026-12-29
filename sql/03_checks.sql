-- Each line counts bad rows. Anything above zero stops the build.
CREATE OR REPLACE VIEW mart.checks AS
SELECT 'one row per order' AS check_name,
       abs((SELECT count(*) FROM raw.orders) - (SELECT count(*) FROM mart.fact_orders)) AS bad
UNION ALL
SELECT 'goods value matches the item table',
       ((SELECT sum(price) FROM raw.order_items) <> (SELECT sum(goods_value) FROM mart.fact_orders))::int
UNION ALL
SELECT 'payments match the payment table',
       ((SELECT sum(amount) FROM raw.order_payments) <> (SELECT sum(paid_value) FROM mart.fact_orders))::int
UNION ALL
SELECT 'delivered orders have a late flag',
       count(*) FROM mart.delivered_orders WHERE is_late IS NULL
UNION ALL
SELECT 'delivered orders have items',
       count(*) FROM mart.delivered_orders WHERE items IS NULL
UNION ALL
SELECT 'nothing arrives before it is bought',
       count(*) FROM mart.delivered_orders WHERE delivered_at < purchased_at
UNION ALL
SELECT 'distances fit inside Brazil',
       count(*) FROM mart.fact_orders WHERE distance_km > 4500;
