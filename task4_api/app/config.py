import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/retail_api")
API_KEY = os.getenv("API_KEY", "change-me")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-me-too")
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "100"))  # requests per minute per key
OAUTH_CLIENT_ID = os.getenv("OAUTH_CLIENT_ID", "demo-client")
OAUTH_CLIENT_SECRET = os.getenv("OAUTH_CLIENT_SECRET", "demo-secret")
