# Week 2 Weekly Assessment - Data + SQL + APIs

Retail client: Order Analytics and Customer API. One folder per task.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d                                   # or use your own PostgreSQL / MongoDB
# create the databases once:
for d in retail_sql retail_perf retail_orm retail_api retail_api_test; do createdb -h localhost -U postgres $d; done
```
Default connection: `postgres:postgres@localhost:5432` (override with env vars shown in each task).
Windows PowerShell: create DBs with `psql -U postgres -c "CREATE DATABASE retail_sql;"` etc.

## Task 1 - SQL Analysis (`task1_sql/`)
`psql -U postgres -d retail_sql -f task1_sql/analysis.sql` (numbered queries; `output.txt` = captured results -
take your screenshot from the psql run).
Decisions: 6 extra orders added (104-109); Divya has no orders so she is the "never ordered" customer;
the top-per-city CTE uses an inner join so Bangalore (no sales) is absent.

## Task 2 - Performance and Safety (`task2_performance/`)
- `perf.sql` - 200,000 rows via `generate_series`, EXPLAIN ANALYZE before/after index.
  My run: Seq Scan **7.4 ms** -> Bitmap Index Scan **0.05 ms** (timings vary by machine; your numbers will differ from the ~40 ms example).
- `get_orders.py` - parameterised query; `'1 OR 1=1'` -> **0 rows**; the unsafe f-string version leaks all 200000 rows (shown for contrast).
- `constraints.sql` - NOT NULL, UNIQUE, FOREIGN KEY, CHECK with one error each (`constraints_output.txt`).

## Task 3 - ORM, Migrations, Transactions (`task3_orm/`)
```bash
cd task3_orm
alembic upgrade head          # 0001 creates tables, 0002 adds customers.phone
alembic history --verbose
python place_order.py         # stock 10 -> 8; forced failure -> stock still 10
MONGO_URI=mongodb://localhost:27017 python mongo_events.py   # customer 1 -> 1300  (MONGO_URI=mock = no server)
```
Decisions: pool_size=5, max_overflow=10; `SELECT ... FOR UPDATE` prevents overselling; `session.begin()` context
manager commits on success and rolls back on any exception; a CHECK (stock >= 0) is a second line of defence.
Migrations were generated with `--autogenerate` (second one after adding `phone` to the model).

## Task 4 - Secured API + Integration Tests (`task4_api/`)
```bash
cd task4_api
cp .env.example .env          # set API_KEY and WEBHOOK_SECRET (never commit .env)
uvicorn app.main:app --reload # docs at /docs
pytest -v                     # uses TEST_DATABASE_URL (retail_api_test): 11 passed
```
- All `/customers` endpoints need `X-API-Key` (401 missing, 403 wrong, constant-time compare, key from `.env`).
- Pagination: `GET /customers?page=1&per_page=5` -> `{items, page, per_page, total}`.
- `POST /webhooks/order-events`: HMAC-SHA256 of the raw body, header `X-Signature: sha256=<hex>`, tampered/missing -> 401,
  valid -> 200 immediately (work runs in a BackgroundTask). It is *not* behind the API key because the sender
  authenticates with the signature instead.
- Rate limiting: per-key window with `X-RateLimit-Limit/Remaining` headers (429 + Retry-After when exceeded).
- `client.py::fetch_all` - offset pagination, token refresh on 401 (client credentials against `/mock/oauth/token`),
  sleeps when `X-RateLimit-Remaining` is 0. Tested with `httpx.MockTransport`.

Sign a webhook manually:
```python
import hmac, hashlib; body=b'{"order_id":1}'
print("sha256="+hmac.new(b"<WEBHOOK_SECRET>", body, hashlib.sha256).hexdigest())
```

## Git
```bash
git init && git add . && git commit -m "Week 2 assessment: tasks 1-4"
```
