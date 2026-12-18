"""Order Analytics / Customer API.

Run:  uvicorn app.main:app --reload
Docs: http://localhost:8000/docs
"""
import logging
import secrets
import time
from collections import defaultdict

from fastapi import BackgroundTasks, Depends, FastAPI, Form, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import config, models, schemas
from app.database import Base, engine, get_db
from app.security import require_api_key, verify_signature

log = logging.getLogger("api")
app = FastAPI(title="Order Analytics & Customer API")

Base.metadata.create_all(bind=engine)  # dev convenience; schema changes belong in Alembic (see task3)

# ---------------------------------------------------------------- rate limiting
_hits: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Fixed 60s sliding window per API key (or client IP). Adds X-RateLimit-* headers."""
    ident = request.headers.get("x-api-key") or (request.client.host if request.client else "anon")
    now = time.time()
    _hits[ident] = [t for t in _hits[ident] if now - t < 60]
    if len(_hits[ident]) >= config.RATE_LIMIT:
        return JSONResponse(
            {"detail": "Rate limit exceeded"}, status_code=429,
            headers={"X-RateLimit-Limit": str(config.RATE_LIMIT), "X-RateLimit-Remaining": "0",
                     "Retry-After": str(int(60 - (now - _hits[ident][0])) + 1)},
        )
    _hits[ident].append(now)
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(config.RATE_LIMIT)
    response.headers["X-RateLimit-Remaining"] = str(config.RATE_LIMIT - len(_hits[ident]))
    return response


# ---------------------------------------------------------------- customers (API-key protected)
@app.post("/customers", response_model=schemas.CustomerOut, status_code=201,
          dependencies=[Depends(require_api_key)])
def create_customer(payload: schemas.CustomerCreate, db: Session = Depends(get_db)):
    customer = models.Customer(**payload.model_dump())
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A customer with this email already exists")
    db.refresh(customer)
    return customer


@app.get("/customers", response_model=schemas.CustomerPage, dependencies=[Depends(require_api_key)])
def list_customers(page: int = Query(1, ge=1), per_page: int = Query(10, ge=1, le=100),
                   db: Session = Depends(get_db)):
    total = db.scalar(select(func.count()).select_from(models.Customer))
    items = db.scalars(
        select(models.Customer).order_by(models.Customer.id).offset((page - 1) * per_page).limit(per_page)
    ).all()
    return {"items": items, "page": page, "per_page": per_page, "total": total}


def _get_or_404(db: Session, customer_id: int) -> models.Customer:
    customer = db.get(models.Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


@app.get("/customers/{customer_id}", response_model=schemas.CustomerOut, dependencies=[Depends(require_api_key)])
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, customer_id)


@app.put("/customers/{customer_id}", response_model=schemas.CustomerOut, dependencies=[Depends(require_api_key)])
def update_customer(customer_id: int, payload: schemas.CustomerCreate, db: Session = Depends(get_db)):
    customer = _get_or_404(db, customer_id)
    for field, value in payload.model_dump().items():
        setattr(customer, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A customer with this email already exists")
    db.refresh(customer)
    return customer


@app.delete("/customers/{customer_id}", status_code=204, dependencies=[Depends(require_api_key)])
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, customer_id))
    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------- webhook (HMAC protected, no API key)
def process_order_event(payload: bytes):
    log.info("processing order event: %s", payload.decode(errors="replace"))  # slow work happens here


@app.post("/webhooks/order-events")
async def order_events(request: Request, background: BackgroundTasks):
    """Senders don't hold our API key; they prove authenticity with an HMAC-SHA256 signature
    of the raw body in the X-Signature header ('sha256=<hex>'). Returns 200 immediately."""
    body = await request.body()
    if not verify_signature(body, request.headers.get("x-signature")):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid signature")
    background.add_task(process_order_event, body)
    return {"status": "received"}


# ---------------------------------------------------------------- mock OAuth token endpoint
VALID_TOKENS: set[str] = set()


@app.post("/mock/oauth/token")
def mock_token(grant_type: str = Form(...), client_id: str = Form(...), client_secret: str = Form(...)):
    """Mock OAuth 2.0 client-credentials endpoint used by client.py."""
    if grant_type != "client_credentials":
        raise HTTPException(400, "unsupported_grant_type")
    if client_id != config.OAUTH_CLIENT_ID or client_secret != config.OAUTH_CLIENT_SECRET:
        raise HTTPException(401, "invalid_client")
    token = secrets.token_urlsafe(24)
    VALID_TOKENS.add(token)
    return {"access_token": token, "token_type": "Bearer", "expires_in": 3600}
