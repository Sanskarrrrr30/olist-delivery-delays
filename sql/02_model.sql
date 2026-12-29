-- Reporting tables: one row per order, so revenue is never counted twice.
DROP SCHEMA IF EXISTS mart CASCADE;
CREATE SCHEMA mart;

-- One point per postcode. A few source points lie in other countries, so only
-- points inside a box around Brazil are used.
CREATE TABLE mart.zip_location AS
SELECT zip_prefix,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY lat) AS lat,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY lng) AS lng
FROM raw.geolocation
WHERE lat BETWEEN -34 AND 6 AND lng BETWEEN -74.5 AND -32
GROUP BY zip_prefix;
ALTER TABLE mart.zip_location ADD PRIMARY KEY (zip_prefix);

CREATE TABLE mart.fact_orders AS
WITH items AS (
    SELECT i.order_id,
           count(*)                    AS items,
           count(DISTINCT i.seller_id) AS sellers,
           sum(i.price)                AS goods_value,
           sum(i.freight)              AS freight_value,
           sum(p.weight_g)             AS weight_g,
           min(i.shipping_limit_at)    AS ship_by
    FROM raw.order_items i
    JOIN raw.products p USING (product_id)
    GROUP BY i.order_id
),
main_item AS (               -- the most expensive item names the order's seller and category
    SELECT DISTINCT ON (i.order_id)
           i.order_id, i.seller_id,
           coalesce(t.category_en, p.category_pt, 'unknown') AS category
    FROM raw.order_items i
    JOIN raw.products p USING (product_id)
    LEFT JOIN raw.category_translation t USING (category_pt)
    ORDER BY i.order_id, i.price DESC, i.item_no
),
payments AS (
    SELECT order_id, sum(amount) AS paid_value
    FROM raw.order_payments
    GROUP BY order_id
),
last_review AS (
    SELECT DISTINCT ON (order_id) order_id, score, created_at
    FROM raw.order_reviews
    ORDER BY order_id, answered_at DESC, review_id
)
SELECT o.order_id,
       o.status,
       c.customer_unique_id,
       c.state                AS customer_state,
       m.seller_id,
       s.state                AS seller_state,
       m.category,
       o.purchased_at,
       o.approved_at,
       o.handed_to_carrier_at,
       o.delivered_at,
       o.promised_at,
       i.ship_by,
       i.items,
       i.sellers,
       i.goods_value,
       i.freight_value,
       i.weight_g,
       p.paid_value,
       r.score                AS review_score,
       r.created_at           AS review_created_at,
       -- Straight-line distance in km (haversine formula). Stays empty when a postcode
       -- has no location. Do not wrap this in least(1, ...): least() skips NULLs, which
       -- would turn every unknown distance into 20,015 km.
       2 * 6371 * asin(sqrt(
           power(sin(radians(cz.lat - sz.lat) / 2), 2)
           + cos(radians(sz.lat)) * cos(radians(cz.lat))
           * power(sin(radians(cz.lng - sz.lng) / 2), 2))) AS distance_km,
       (o.promised_at::date - o.purchased_at::date)  AS promised_days,
       (o.delivered_at::date - o.purchased_at::date) AS actual_days,
       -- Late = arrived after the promised day. Arriving on the day itself is on time.
       (o.delivered_at::date - o.promised_at::date)  AS days_after_promise,
       (o.delivered_at::date > o.promised_at::date)  AS is_late,
       (o.handed_to_carrier_at > i.ship_by)          AS seller_shipped_late,
       (o.status = 'delivered' AND o.delivered_at IS NOT NULL) AS is_delivered
FROM raw.orders o
JOIN raw.customers c USING (customer_id)
LEFT JOIN items i       USING (order_id)
LEFT JOIN main_item m   USING (order_id)
LEFT JOIN raw.sellers s ON s.seller_id = m.seller_id
LEFT JOIN payments p    USING (order_id)
LEFT JOIN last_review r USING (order_id)
LEFT JOIN mart.zip_location cz ON cz.zip_prefix = c.zip_prefix
LEFT JOIN mart.zip_location sz ON sz.zip_prefix = s.zip_prefix;

ALTER TABLE mart.fact_orders ADD PRIMARY KEY (order_id);
CREATE INDEX ON mart.fact_orders (purchased_at);
CREATE INDEX ON mart.fact_orders (seller_id);

-- The one definition every question below uses.
CREATE VIEW mart.delivered_orders AS
SELECT * FROM mart.fact_orders WHERE is_delivered;
