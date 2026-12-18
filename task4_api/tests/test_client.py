"""Tests for fetch_all using httpx.MockTransport (no network, no sleeping)."""
import httpx

from client import fetch_all

TOKEN_URL = "http://mock/oauth/token"
URL = "http://mock/customers"


def build_http(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_fetch_all_paginates_refreshes_token_and_sleeps_on_rate_limit():
    state = {"tokens": 0, "calls": 0}
    sleeps = []

    def handler(req: httpx.Request):
        if req.url.path == "/oauth/token":
            state["tokens"] += 1
            return httpx.Response(200, json={"access_token": f"tok{state['tokens']}"})
        state["calls"] += 1
        page = int(req.url.params["page"])
        if state["calls"] == 2:                      # simulate token expiry on 2nd request
            if req.headers["Authorization"] == "Bearer tok1":
                return httpx.Response(401)
        data = {"items": [{"id": page * 10 + i} for i in range(2)], "page": page, "per_page": 2, "total": 6}
        remaining = "0" if page == 3 else "5"        # budget exhausted on last page
        return httpx.Response(200, json=data, headers={"X-RateLimit-Remaining": remaining, "Retry-After": "2"})

    rows = fetch_all(URL, TOKEN_URL, "id", "secret", per_page=2, http=build_http(handler), sleep=sleeps.append)
    assert len(rows) == 6                 # 3 pages x 2 items
    assert state["tokens"] == 2           # initial token + 1 refresh after 401
    assert sleeps == [2.0]                # slept once when X-RateLimit-Remaining hit 0
