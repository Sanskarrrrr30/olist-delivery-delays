-- Q4. How much do late deliveries hurt review scores?
SELECT CASE
           WHEN days_after_promise <= -8 THEN '1. 8+ days early'
           WHEN days_after_promise <= -1 THEN '2. 1-7 days early'
           WHEN days_after_promise = 0   THEN '3. on the promised day'
           WHEN days_after_promise <= 3  THEN '4. 1-3 days late'
           WHEN days_after_promise <= 7  THEN '5. 4-7 days late'
           ELSE                               '6. 8+ days late'
       END                                            AS arrival,
       count(*)                                       AS reviewed_orders,
       round(avg(review_score), 2)                    AS avg_score,
       round(100.0 * avg((review_score = 1)::int), 1) AS one_star_pct,
       round(100.0 * avg((review_score = 5)::int), 1) AS five_star_pct
FROM mart.delivered_orders
WHERE review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;
