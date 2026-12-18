import os

# must be set BEFORE app modules import
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/retail_api_test")
os.environ["API_KEY"] = "test-key"
os.environ["WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ["RATE_LIMIT"] = "10000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth():
    return {"X-API-Key": "test-key"}
