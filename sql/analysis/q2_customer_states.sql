-- Q2. Which customer states get the most late deliveries, by rate and by number?
SELECT customer_state,
       count(*)                                       AS delivered_orders,
       sum(is_late::int)                              AS late_orders,
       round(100.0 * avg(is_late::int), 1)            AS late_pct,
       round(100.0 * sum(is_late::int) / sum(sum(is_late::int)) OVER (), 1) AS share_of_all_late,
       round(avg(actual_days), 1)                     AS avg_actual_days,
       round(avg(promised_days), 1)                   AS avg_promised_days
FROM mart.delivered_orders
GROUP BY customer_state
ORDER BY late_orders DESC;
