-- Counts behind the dashboard: one row per customer state and month.
-- Only counts and sums are exported, so any filter can add them up correctly.
CREATE OR REPLACE VIEW mart.dashboard AS
SELECT customer_state                                                        AS state,
       to_char(purchased_at, 'YYYY-MM')                                      AS month,
       count(*)                                                              AS orders,
       sum(is_late::int)                                                     AS late,
       round(sum(goods_value))::bigint                                       AS goods,
       -- orders with a usable handover time: [seller on time, seller late]
       count(*) FILTER (WHERE usable AND NOT seller_late)                    AS s_ok,
       count(*) FILTER (WHERE usable AND seller_late)                        AS s_slow,
       count(*) FILTER (WHERE usable AND NOT seller_late AND is_late)        AS s_ok_late,
       count(*) FILTER (WHERE usable AND seller_late AND is_late)            AS s_slow_late,
       round((sum(seller_days)  FILTER (WHERE usable AND is_late))::numeric, 2)     AS late_seller_days,
       round((sum(carrier_days) FILTER (WHERE usable AND is_late))::numeric, 2)     AS late_carrier_days,
       round((sum(seller_days)  FILTER (WHERE usable AND NOT is_late))::numeric, 2) AS ok_seller_days,
       round((sum(carrier_days) FILTER (WHERE usable AND NOT is_late))::numeric, 2) AS ok_carrier_days,
       coalesce(sum(promised_days) FILTER (WHERE usable AND is_late), 0)            AS late_promised_days,
       coalesce(sum(promised_days) FILTER (WHERE usable AND NOT is_late), 0)        AS ok_promised_days
FROM (
    SELECT *,
           coalesce(seller_shipped_late, false)                                  AS seller_late,
           coalesce(handed_to_carrier_at BETWEEN purchased_at AND delivered_at, false) AS usable,
           extract(epoch FROM handed_to_carrier_at - purchased_at) / 86400       AS seller_days,
           extract(epoch FROM delivered_at - handed_to_carrier_at) / 86400       AS carrier_days
    FROM mart.delivered_orders
    WHERE purchased_at >= '2017-01-01'
) d
GROUP BY 1, 2;

CREATE OR REPLACE VIEW mart.dashboard_reviews AS
SELECT customer_state AS state,
       CASE WHEN days_after_promise <= -8 THEN 0 WHEN days_after_promise <= -1 THEN 1
            WHEN days_after_promise = 0 THEN 2 WHEN days_after_promise <= 3 THEN 3
            WHEN days_after_promise <= 7 THEN 4 ELSE 5 END AS bucket,
       count(*)                          AS n,
       sum(review_score)                 AS score_sum,
       sum((review_score = 1)::int)      AS one_star
FROM mart.delivered_orders
WHERE review_score IS NOT NULL AND purchased_at >= '2017-01-01'
GROUP BY 1, 2;
