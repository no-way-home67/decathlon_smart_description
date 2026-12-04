"""Real end-to-end check against a RUNNING API (default http://localhost:8000).

    .venv\\Scripts\\python scripts\\smoke_test.py [--base http://localhost:8000] [--lang fr]

It creates a real test account (smoke-<time>@example.com), a cart and a simulated order in the
data/ files, then prints PASS/FAIL for each step. Exit code 1 if any step fails.
"""
from __future__ import annotations

import argparse
import sys
import time
import uuid

import httpx

RESULTS: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append((ok, name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ->  ' + detail) if detail else ''}")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--lang", default="fr")
    a = ap.parse_args()
    api = httpx.Client(base_url=f"{a.base}/api", timeout=60)
    session = {"X-Session-ID": f"smoke-{uuid.uuid4().hex[:16]}"}

    try:
        h = api.get("/health")
    except httpx.HTTPError as exc:
        check("API reachable", False, str(exc))
        return 1
    check("API reachable", h.status_code == 200, h.text[:80])

    anon = api.get("/ai/products/gravel/page", params={"language": a.lang}).json()
    d = anon["description"]
    check("anonymous -> accessible level", d["expertise_level"] == "amateur" and d["expertise_level_assumed"], d["expertise_level"])
    check("description text", bool(d["summary"]), f"generated_by={d['generated_by']} cache={anon['from_cache']}")
    check("reviews selected", len(anon["reviews"]["selected"]) > 0, f"{anon['reviews']['considered']} considered")

    sugg = api.get("/ai/products/gravel/suggestions", params={"language": a.lang}).json()
    check("gear suggestions (helmet first)", sugg and sugg[0]["id"] == "helmet", ", ".join(s["title"] for s in sugg))

    product = api.get("/products/gravel").json()
    variant = next((v for v in product["variants"] if v["sku_available"] and v["available_online"]), None)
    check("an available size", variant is not None, variant and variant["size"])
    cart = api.post("/carts/items", headers=session, json={"product_id": "gravel", "variant_id": variant["variant_id"], "quantity": 1})
    check("add bike to cart", cart.status_code == 200, f"subtotal {cart.json().get('subtotal')}")

    email = f"smoke-{int(time.time())}@example.com"
    reg = api.post("/auth/register", json={
        "first_name": "Smoke", "last_name": "Test", "email": email, "password": "smoke-test-password",
        "experience_level": "expert", "sport": "cycling", "goals": ["bikepacking"],
    })
    check("register account", reg.status_code == 201, email)
    login = api.post("/auth/login", json={"email": email, "password": "smoke-test-password"})
    check("login", login.status_code == 200)
    token = login.json().get("token", "")
    me = api.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    check("me with token", me.status_code == 200)
    user_id = me.json().get("id")
    bad = api.post("/auth/login", json={"email": email, "password": "wrong-password"})
    check("wrong password refused", bad.status_code == 401)

    page = api.get("/ai/products/gravel/page", params={"user_id": user_id, "language": a.lang}).json()
    check("expert account -> technical page", page["description"]["expertise_level"] == "professional", page["level"]["source"])

    advice = api.get("/ai/cart/suggestions", headers=session, params={"user_id": user_id, "language": a.lang}).json()
    check("AI cart advice", advice["items_count"] == 1 and advice["suggestions"], f"[{advice['advice_source']}] {advice['advice'][:140]}")

    order = api.post("/orders/checkout", headers=session, json={"user_id": user_id})
    check("checkout (simulated)", order.status_code == 201, order.json().get("order_number", "") if order.status_code == 201 else order.text[:100])
    hist = api.get(f"/users/{user_id}/orders").json()
    check("order saved on the account", hist.get("total") == 1)
    api.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    check("logout invalidates token", api.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401)

    failed = [r for r in RESULTS if not r[0]]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
