-- Q6. Are the promised dates any good? Compare them with what really happened.
-- "days_needed_90" is the promise that 90% of a state's past orders would have met.
SELECT customer_state,
       count(*)                                       AS delivered_orders,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY promised_days) AS usual_promise,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY actual_days)   AS usual_delivery,
       percentile_disc(0.9) WITHIN GROUP (ORDER BY actual_days)   AS days_needed_90,
       round(100.0 * avg(is_late::int), 1)            AS late_pct,
       round(100.0 * avg((days_after_promise <= -8)::int), 1) AS over_a_week_early_pct
FROM mart.delivered_orders
GROUP BY customer_state
HAVING count(*) >= 300                                -- skip states with too few orders
ORDER BY delivered_orders DESC;
