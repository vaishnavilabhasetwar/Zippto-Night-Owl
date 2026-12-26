-- Business-question SQL templates.
-- Tables/columns are from data/cleaned/clean_delivered_orders.csv.
-- The Python pipeline creates outputs/answer_table.csv with calculated results.
-- Import clean_delivered_orders.csv into DuckDB as clean_delivered_orders.

-- Q1. Delivered orders after cleaning
SELECT COUNT(DISTINCT order_id) AS delivered_orders
FROM clean_delivered_orders;

-- Q2. Net GMV by city (refund amount already linked into refunded_gmv)
SELECT city, SUM(gmv - refunded_gmv) AS net_gmv
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY city ORDER BY net_gmv DESC;

-- Q3. Night-order share since launch
SELECT 100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_share_pct
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00';

-- Q4. AOV (GMV) night vs day
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS aov
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q5. On-time percentage
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_pct
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q6. Contribution margin per order (pre-calculated by Python using the cost sheet)
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(contribution_margin) AS contribution_margin_per_order
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q7. City with lowest night contribution margin per order
SELECT city, AVG(contribution_margin) AS night_margin_per_order
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' AND is_night
GROUP BY city ORDER BY night_margin_per_order ASC;

-- Q8. Night repeat rate
WITH customer_night_orders AS (
  SELECT customer_id, COUNT(*) AS n
  FROM clean_delivered_orders
  WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' AND is_night
  GROUP BY customer_id
)
SELECT 100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS night_repeat_rate_pct
FROM customer_night_orders;

-- Q9. Refund rate by period
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       100.0 * SUM(refunded_gmv) / NULLIF(SUM(gmv), 0) AS refund_rate_pct
FROM clean_delivered_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q10/Q11 are audit counts from raw input, reported in data_quality_audit.csv.
-- Q12. Experiment per assigned user (keep zero-order assigned users)
SELECT experiment_group,
       COUNT(DISTINCT customer_id) AS assigned_users,
       SUM(night_orders) AS night_orders,
       AVG(night_orders) AS night_orders_per_assigned_user
FROM experiment_user_level
GROUP BY experiment_group;
