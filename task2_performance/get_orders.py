"""Task 2 (part 2): parameterised query vs SQL injection.

Run:  python get_orders.py
Env:  PERF_DATABASE_URL (default postgresql://postgres:postgres@localhost:5432/retail_perf)
Needs big_orders from perf.sql.
"""
import os

import psycopg2

DSN = os.getenv("PERF_DATABASE_URL", "postgresql+psycopg2://postgres:User%40123@localhost:5432/retail_perf")


def get_orders(customer_id):
    """SAFE: the value is sent separately from the SQL text (%s placeholder).
    The driver/DB never parses it as SQL, so '1 OR 1=1' is just a (bad) literal."""
    conn = psycopg2.connect(DSN)
    try:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    "SELECT id, customer_id, amount FROM big_orders WHERE customer_id = %s",
                    (customer_id,),
                )
                return cur.fetchall()
            except psycopg2.errors.InvalidTextRepresentation:
                # '1 OR 1=1' is not a valid integer -> no match, nothing leaks
                conn.rollback()
                return []
    finally:
        conn.close()


def get_orders_unsafe(customer_id):
    """UNSAFE (demo only): string formatting lets input change the query."""
    conn = psycopg2.connect(DSN)
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT id FROM big_orders WHERE customer_id = {customer_id}")
            return cur.fetchall()
    finally:
        conn.close()


if __name__ == "__main__":
    print("get_orders(1)          ->", len(get_orders(1)), "rows (normal input)")
    rows = get_orders("1 OR 1=1")
    print("get_orders('1 OR 1=1') ->", len(rows), "rows   <- injection blocked")
    print("UNSAFE version with same input ->", len(get_orders_unsafe("1 OR 1=1")), "rows (whole table leaked!)")
