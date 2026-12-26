-- Reference SQL for the cleaning logic.
-- Run against the DuckDB database created by run_analysis.py.
-- Timestamp conversion is performed in Python because source_system determines
-- whether a timestamp is UTC (legacy_pos) or naive IST (app).

-- Inspect raw data quality
SELECT COUNT(*) AS raw_rows FROM raw_orders;
SELECT source_system, COUNT(*) AS rows FROM raw_orders GROUP BY 1;
SELECT status, COUNT(*) AS rows FROM raw_orders GROUP BY 1;
SELECT city, COUNT(*) AS rows FROM raw_orders GROUP BY 1 ORDER BY 2 DESC;

-- Duplicate order IDs (refund rows have their own -R IDs)
SELECT order_id, COUNT(*) AS copies
FROM raw_orders
GROUP BY order_id
HAVING COUNT(*) > 1
ORDER BY copies DESC;

-- The cleaned delivered table is exported by the Python pipeline.
SELECT COUNT(*) AS clean_delivered_orders
FROM clean_delivered_orders;
