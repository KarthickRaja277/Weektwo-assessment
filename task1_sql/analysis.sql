-- Week 2 Assessment - Task 1: SQL Analysis
-- Run:  psql -U postgres -d retail_sql -f analysis.sql
-- Database: retail_sql (PostgreSQL 14+)

DROP TABLE IF EXISTS orders, products, customers CASCADE;

CREATE TABLE customers (
    id   INT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL
);

CREATE TABLE orders (
    id          INT PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(id),
    amount      NUMERIC(10,2) NOT NULL,
    ordered_at  DATE NOT NULL
);

CREATE TABLE products (
    id    INT PRIMARY KEY,
    name  TEXT NOT NULL,
    attrs JSONB NOT NULL
);

INSERT INTO customers VALUES
 (1,'Arun','Chennai'), (2,'Priya','Mumbai'),
 (3,'Rahul','Chennai'), (4,'Divya','Bangalore');

-- 3 given orders + 6 extra orders of my own (104-109)
INSERT INTO orders VALUES
 (101,1,700,'2026-01-05'), (102,1,600,'2026-02-10'), (103,2,300,'2026-01-20'),
 (104,2,900,'2026-02-14'), (105,3,450,'2026-02-18'), (106,3,800,'2026-03-02'),
 (107,1,250,'2026-03-05'), (108,2,150,'2026-03-12'), (109,3,350,'2026-03-20');

INSERT INTO products VALUES
 (1,'Laptop A','{"brand":"Dell","ram":16}'),
 (2,'Laptop B','{"brand":"HP","ram":8}');

\echo '--- Q1: total sales per customer, only customers above 1000 (JOIN + GROUP BY + HAVING)'
SELECT c.id, c.name, SUM(o.amount) AS total_sales
FROM customers c
JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name
HAVING SUM(o.amount) > 1000
ORDER BY total_sales DESC;

\echo '--- Q2: customers who have never ordered (LEFT JOIN ... IS NULL)'
SELECT c.id, c.name, c.city
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.id IS NULL;

\echo '--- Q3: top customer per city (CTE + ROW_NUMBER)'
WITH city_totals AS (
    SELECT c.city, c.id, c.name, SUM(o.amount) AS total_sales
    FROM customers c
    JOIN orders o ON o.customer_id = c.id
    GROUP BY c.city, c.id, c.name
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY city ORDER BY total_sales DESC) AS rn
    FROM city_totals
)
SELECT city, name, total_sales
FROM ranked
WHERE rn = 1
ORDER BY city;
-- Note: Bangalore does not appear because Divya has no orders (inner join).

\echo '--- Q4: rank orders per customer by amount (ROW_NUMBER) and previous order amount (LAG)'
SELECT customer_id, id AS order_id, ordered_at, amount,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY amount DESC) AS amount_rank,
       LAG(amount) OVER (PARTITION BY customer_id ORDER BY ordered_at)   AS previous_order_amount
FROM orders
ORDER BY customer_id, ordered_at;

\echo '--- Q5: JSONB - Dell products (@>) and RAM extracted with ->>'
SELECT id, name, attrs ->> 'ram' AS ram
FROM products
WHERE attrs @> '{"brand": "Dell"}';

\echo '--- Q5b: RAM and brand for all products'
SELECT name, attrs ->> 'brand' AS brand, (attrs ->> 'ram')::int AS ram_gb FROM products;
