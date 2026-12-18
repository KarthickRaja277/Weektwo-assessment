"""API client: offset pagination + OAuth client-credentials token refresh on 401 + rate-limit sleep.

Usage:
    from client import fetch_all
    rows = fetch_all("http://localhost:8000/customers", token_url="http://localhost:8000/mock/oauth/token",
                     client_id="demo-client", client_secret="demo-secret", extra_headers={"X-API-Key": "..."})
"""
import time

import httpx


def get_token(http: httpx.Client, token_url: str, client_id: str, client_secret: str) -> str:
    r = http.post(token_url, data={"grant_type": "client_credentials",
                                   "client_id": client_id, "client_secret": client_secret})
    r.raise_for_status()
    return r.json()["access_token"]


def fetch_all(url: str, token_url: str, client_id: str, client_secret: str, per_page: int = 5,
              extra_headers: dict | None = None, http: httpx.Client | None = None,
              sleep=time.sleep, max_retries: int = 3) -> list[dict]:
    """Fetch every page of `url` (?page=&per_page=) and return all items."""
    http = http or httpx.Client()
    token = get_token(http, token_url, client_id, client_secret)
    results, page = [], 1

    while True:
        for attempt in range(max_retries + 1):
            headers = {"Authorization": f"Bearer {token}", **(extra_headers or {})}
            resp = http.get(url, params={"page": page, "per_page": per_page}, headers=headers)

            if resp.status_code == 401 and attempt < max_retries:   # token expired -> refresh and retry
                token = get_token(http, token_url, client_id, client_secret)
                continue
            if resp.status_code == 429 and attempt < max_retries:   # throttled -> wait and retry
                sleep(float(resp.headers.get("Retry-After", 1)))
                continue
            resp.raise_for_status()
            break

        data = resp.json()
        results.extend(data["items"])

        if resp.headers.get("X-RateLimit-Remaining") == "0":        # budget used up -> pause
            sleep(float(resp.headers.get("Retry-After", 1)))

        if page * data["per_page"] >= data["total"] or not data["items"]:
            return results
        page += 1
