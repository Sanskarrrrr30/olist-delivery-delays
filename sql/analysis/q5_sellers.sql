-- Q5. Do a few sellers cause most of the late shipping?
-- Counts orders that missed the seller's own shipping deadline, so carrier delays are left out.
WITH per_seller AS (
    SELECT seller_id, seller_state,
           count(*)                                      AS delivered_orders,
           count(*) FILTER (WHERE seller_shipped_late)   AS shipped_late,
           count(*) FILTER (WHERE is_late)               AS arrived_late
    FROM mart.delivered_orders
    GROUP BY seller_id, seller_state
),
ranked AS (
    SELECT *,
           row_number() OVER (ORDER BY shipped_late DESC, seller_id)                 AS seller_rank,
           sum(shipped_late) OVER (ORDER BY shipped_late DESC, seller_id)            AS running_late,
           sum(shipped_late) OVER ()                                                 AS all_late,
           count(*) OVER ()                                                          AS all_sellers
    FROM per_seller
)
SELECT seller_rank,
       left(seller_id, 8)                                       AS seller,
       seller_state,
       delivered_orders,
       shipped_late,
       round(100.0 * shipped_late / delivered_orders, 1)        AS shipped_late_pct,
       round(100.0 * arrived_late / delivered_orders, 1)        AS arrived_late_pct,
       round(100.0 * running_late / all_late, 1)                AS running_share_of_late_shipping,
       round(100.0 * seller_rank / all_sellers, 1)              AS share_of_sellers
FROM ranked
ORDER BY seller_rank;
