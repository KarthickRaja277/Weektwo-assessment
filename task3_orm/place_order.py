"""Transaction-safe order placement + atomicity demo.

Run:  python place_order.py
"""
from decimal import Decimal

from sqlalchemy import select

from database import SessionLocal, engine
from models import Base, Customer, Order, Product


class InsufficientStock(Exception):
    pass


def place_order(customer_id: int, product_id: int, qty: int, fail_after_stock_update: bool = False) -> int:
    """Reduce stock and insert the order in ONE transaction.
    Any exception (insufficient stock, forced error, DB error) rolls back everything."""
    with SessionLocal() as session:
        with session.begin():  # commit on success, rollback on any exception
            # SELECT ... FOR UPDATE locks the row so concurrent orders can't oversell
            product = session.execute(
                select(Product).where(Product.id == product_id).with_for_update()
            ).scalar_one_or_none()
            if product is None:
                raise ValueError(f"product {product_id} not found")
            if session.get(Customer, customer_id) is None:
                raise ValueError(f"customer {customer_id} not found")
            if product.stock < qty:
                raise InsufficientStock(f"only {product.stock} in stock, requested {qty}")

            product.stock -= qty
            session.flush()  # stock UPDATE is sent to the DB (still uncommitted)

            if fail_after_stock_update:
                raise RuntimeError("forced failure after stock update")

            order = Order(customer_id=customer_id, product_id=product_id, qty=qty,
                          amount=product.price * qty)
            session.add(order)
            session.flush()
            return order.id


def get_stock(product_id: int) -> int:
    with SessionLocal() as s:
        return s.get(Product, product_id).stock


def seed():
    """Reset demo data (tables come from Alembic: run `alembic upgrade head` first)."""
    with SessionLocal() as s, s.begin():
        s.query(Order).delete()
        s.query(Product).delete()
        s.query(Customer).delete()
        s.add(Customer(id=1, name="Arun", city="Chennai", phone="9999900001"))
        s.add(Product(id=1, name="Laptop A", price=Decimal("650.00"), stock=10))


if __name__ == "__main__":
    seed()
    print("Pool:", engine.pool.status())

    before = get_stock(1)
    oid = place_order(1, 1, 2)
    print(f"Order placed: order_id={oid}, stock {before} -> {get_stock(1)}")

    # reset stock to 10 for the atomicity proof
    with SessionLocal() as s, s.begin():
        s.get(Product, 1).stock = 10
    try:
        place_order(1, 1, 2, fail_after_stock_update=True)
    except RuntimeError as e:
        print(f"Forced failure: {e} -> rolled back, stock still {get_stock(1)}")

    try:
        place_order(1, 1, 999)
    except InsufficientStock as e:
        print(f"Insufficient stock: {e} -> rolled back, stock still {get_stock(1)}")

    with SessionLocal() as s:
        print("Orders in DB:", s.query(Order).count(), "(only the successful one)")
