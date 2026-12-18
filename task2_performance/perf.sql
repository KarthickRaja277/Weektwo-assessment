-- Task 2 (part 1): EXPLAIN ANALYZE before/after index on 200,000 rows
-- Run: psql -U postgres -d retail_perf -f perf.sql
\timing off
DROP TABLE IF EXISTS big_orders;
CREATE TABLE big_orders (
    id          BIGSERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    amount      NUMERIC(10,2) NOT NULL,
    ordered_at  TIMESTAMP NOT NULL
);

INSERT INTO big_orders (customer_id, amount, ordered_at)
SELECT (random()*50000)::int + 1,
       round((random()*1000)::numeric, 2),
       now() - (random()*365 || ' days')::interval
FROM generate_series(1, 200000);

ANALYZE big_orders;
SELECT count(*) AS rows_loaded FROM big_orders;

\echo '=== BEFORE INDEX (expect Seq Scan) ==='
EXPLAIN ANALYZE SELECT * FROM big_orders WHERE customer_id = 4242;

CREATE INDEX idx_big_orders_customer_id ON big_orders (customer_id);
ANALYZE big_orders;

\echo '=== AFTER INDEX (expect Index/Bitmap Scan) ==='
EXPLAIN ANALYZE SELECT * FROM big_orders WHERE customer_id = 4242;
