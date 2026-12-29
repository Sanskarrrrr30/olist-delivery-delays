-- Q3. When an order is late, was the seller slow to ship or was the carrier slow?
-- "Seller late" means the parcel reached the carrier after the seller's shipping deadline.
WITH steps AS (
    SELECT is_late,
           coalesce(seller_shipped_late, false)                             AS seller_late,
           extract(epoch FROM handed_to_carrier_at - purchased_at) / 86400  AS days_with_seller,
           extract(epoch FROM delivered_at - handed_to_carrier_at) / 86400  AS days_with_carrier
    FROM mart.delivered_orders
    WHERE handed_to_carrier_at BETWEEN purchased_at AND delivered_at        -- skip broken timestamps
)
SELECT seller_late,
       count(*)                                       AS delivered_orders,
       sum(is_late::int)                              AS late_orders,
       round(100.0 * avg(is_late::int), 1)            AS late_pct,
       round(100.0 * sum(is_late::int) / sum(sum(is_late::int)) OVER (), 1) AS share_of_all_late,
       round((avg(days_with_seller)  FILTER (WHERE is_late))::numeric, 1)     AS late_days_with_seller,
       round((avg(days_with_carrier) FILTER (WHERE is_late))::numeric, 1)     AS late_days_with_carrier,
       round((avg(days_with_seller)  FILTER (WHERE NOT is_late))::numeric, 1) AS ontime_days_with_seller,
       round((avg(days_with_carrier) FILTER (WHERE NOT is_late))::numeric, 1) AS ontime_days_with_carrier
FROM steps
GROUP BY seller_late
ORDER BY seller_late;
