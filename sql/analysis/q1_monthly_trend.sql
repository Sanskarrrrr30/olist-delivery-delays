-- Q1. How big is the late-delivery problem, and when was it worst?
SELECT date_trunc('month', purchased_at)::date        AS month,
       count(*)                                       AS delivered_orders,
       round(sum(goods_value))                        AS goods_value,
       sum(is_late::int)                              AS late_orders,
       round(100.0 * avg(is_late::int), 1)            AS late_pct
FROM mart.delivered_orders
WHERE purchased_at >= '2017-01-01'                    -- 2016 has under 300 delivered orders
GROUP BY 1
ORDER BY 1;
