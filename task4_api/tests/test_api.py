import json

from app.security import sign

CUSTOMER = {"name": "Arun", "email": "arun@example.com", "city": "Chennai"}


def make(client, auth, **over):
    return client.post("/customers", json={**CUSTOMER, **over}, headers=auth)


# ---- success
def test_create_and_get_customer_success(client, auth):
    r = make(client, auth)
    assert r.status_code == 201
    cid = r.json()["id"]
    assert client.get(f"/customers/{cid}", headers=auth).json()["email"] == "arun@example.com"


def test_list_customers_pagination(client, auth):
    for i in range(7):
        make(client, auth, email=f"u{i}@example.com", name=f"U{i}")
    r = client.get("/customers?page=1&per_page=5", headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 5 and body["total"] == 7
    assert len(client.get("/customers?page=2&per_page=5", headers=auth).json()["items"]) == 2


def test_update_and_delete_customer(client, auth):
    cid = make(client, auth).json()["id"]
    r = client.put(f"/customers/{cid}", json={**CUSTOMER, "city": "Mumbai"}, headers=auth)
    assert r.status_code == 200 and r.json()["city"] == "Mumbai"
    assert client.delete(f"/customers/{cid}", headers=auth).status_code == 204
    assert client.get(f"/customers/{cid}", headers=auth).status_code == 404


# ---- auth
def test_missing_api_key_returns_401(client):
    assert client.get("/customers").status_code == 401


def test_wrong_api_key_returns_403(client):
    assert client.get("/customers", headers={"X-API-Key": "nope"}).status_code == 403


# ---- errors
def test_get_unknown_customer_returns_404(client, auth):
    assert client.get("/customers/9999", headers=auth).status_code == 404


def test_duplicate_email_returns_409(client, auth):
    assert make(client, auth).status_code == 201
    assert make(client, auth, name="Other").status_code == 409


def test_invalid_email_returns_422(client, auth):
    assert make(client, auth, email="not-an-email").status_code == 422


# ---- webhook
def test_webhook_valid_signature_returns_200(client):
    body = json.dumps({"order_id": 1, "event": "order_placed"}).encode()
    r = client.post("/webhooks/order-events", content=body,
                    headers={"X-Signature": sign(body), "Content-Type": "application/json"})
    assert r.status_code == 200 and r.json() == {"status": "received"}


def test_webhook_tampered_body_returns_401(client):
    body = json.dumps({"order_id": 1, "amount": 100}).encode()
    sig = sign(body)
    tampered = json.dumps({"order_id": 1, "amount": 999999}).encode()
    r = client.post("/webhooks/order-events", content=tampered,
                    headers={"X-Signature": sig, "Content-Type": "application/json"})
    assert r.status_code == 401
