"""SQLAlchemy engine with a configured connection pool."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv(
    "ORM_DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/retail_orm"
)

engine = create_engine(
    DATABASE_URL,
    pool_size=5,         # connections kept open in the pool
    max_overflow=10,     # extra temporary connections allowed under load
    pool_timeout=30,     # seconds to wait for a free connection
    pool_pre_ping=True,  # test connections before use (drops stale ones)
)
SessionLocal = sessionmaker(bind=engine)
