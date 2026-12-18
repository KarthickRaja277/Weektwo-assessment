-- Task 2 (part 3): constraints and one error per violation
-- Run: psql -U postgres -d retail_perf -f constraints.sql   (errors are expected and shown on purpose)
DROP TABLE IF EXISTS orders_v2, customers_v2 CASCADE;

CREATE TABLE customers_v2 (
    id    SERIAL PRIMARY KEY,
    name  TEXT NOT NULL,                       -- NOT NULL
    email TEXT NOT NULL UNIQUE                 -- UNIQUE
);

CREATE TABLE orders_v2 (
    id          SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers_v2(id),   -- FOREIGN KEY
    amount      NUMERIC(10,2) NOT NULL CHECK (amount > 0)   -- CHECK
);

INSERT INTO customers_v2 (name, email) VALUES ('Arun', 'arun@example.com');
INSERT INTO orders_v2 (customer_id, amount) VALUES (1, 500);   -- valid row

\echo '--- 1. NOT NULL violation'
INSERT INTO customers_v2 (name, email) VALUES (NULL, 'x@example.com');

\echo '--- 2. UNIQUE violation'
INSERT INTO customers_v2 (name, email) VALUES ('Arun Again', 'arun@example.com');

\echo '--- 3. FOREIGN KEY violation'
INSERT INTO orders_v2 (customer_id, amount) VALUES (999, 100);

\echo '--- 4. CHECK violation'
INSERT INTO orders_v2 (customer_id, amount) VALUES (1, -50);
