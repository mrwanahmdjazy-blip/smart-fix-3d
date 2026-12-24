"""Live HTTP smoke check against a running backend (does not call paid providers).

Run:  .venv/Scripts/python.exe scripts/smoke_http.py [base_url]
It registers a throw-away account, checks free access + catalog + gated AI
setup messages, checks admin access, then deletes the throw-away account.
"""
from __future__ import annotations

import sys
import time
import uuid

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
API = f"{BASE}/api/v1"
results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f" -- {detail}" if detail else ""))


def main() -> int:
    client = httpx.Client(timeout=30)
    for _ in range(40):
        try:
            if client.get(f"{API}/health").status_code == 200:
                break
        except Exception:
            pass
        time.sleep(0.5)

    r = client.get(f"{API}/health")
    check("health 200", r.status_code == 200, r.text[:120])

    r = client.get(f"{API}/catalog/categories")
    cats = r.json().get("categories", []) if r.status_code == 200 else []
    check("catalog categories", r.status_code == 200 and len(cats) == 4, f"{len(cats)} categories")
    models = [m for c in cats for m in c.get("models", [])]
    check("supported models seeded", len(models) >= 9, f"{len(models)} models")
    check("each model has asset + components", all(m.get("asset") and len(m.get("components", [])) >= 5 for m in models))
    phone = next((m for m in models if m.get("category_slug") == "smartphone"), None)
    check("smartphone model available", phone is not None, phone["name"] if phone else "")

    if phone and phone.get("asset"):
        r = client.get(BASE + phone["asset"]["file_url"])
        check("GLB asset served", r.status_code == 200 and r.content[:4] == b"glTF", f"{len(r.content)} bytes")

    r = client.post(f"{API}/auth/register", json={
        "email": f"smoke_{uuid.uuid4().hex[:10]}@example.com", "password": "SmokeTest2026",
        "full_name": "Smoke Tester", "language": "en", "country": "Test", "accept_terms": True,
    })
    ok = r.status_code == 201
    data = r.json() if ok else {}
    token = data.get("access_token", "")
    user = data.get("user", {})
    check("register 201", ok, r.text[:160] if not ok else user.get("email", ""))
    check("free account, no subscription", ok and "subscription" not in user)
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get(f"{API}/account/overview", headers=headers)
    ov = r.json() if r.status_code == 200 else {}
    check("overview 200", r.status_code == 200 and ov.get("user", {}).get("email") == user.get("email"))
    check("overview notifications list", isinstance(ov.get("notifications"), list))

    r = client.post(f"{API}/feedback/bug-reports", headers=headers, json={
        "kind": "bug", "title": "Smoke test report", "description": "Automated smoke check for the bug report form.", "page": "/report-problem",
    })
    check("bug report created 201", r.status_code == 201 and r.json().get("status") == "open", f"{r.status_code}")
    r = client.get(f"{API}/feedback/bug-reports", headers=headers)
    check("bug report listed for owner", r.status_code == 200 and any(x.get("title") == "Smoke test report" for x in r.json().get("reports", [])))

    # Billing is removed: no checkout, no status endpoint.
    r = client.get(f"{API}/billing/status", headers=headers)
    check("billing status removed (404)", r.status_code == 404, str(r.status_code))
    r = client.post(f"{API}/billing/checkout", headers=headers, json={"confirm_charge": True})
    check("billing checkout removed (404)", r.status_code == 404, str(r.status_code))

    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(phone["id"]) if phone else "1",
        "problem_description": "My phone screen flickers after a small drop and the battery drains faster than usual.",
        "symptoms": "[]", "answers": "{}", "language": "en",
    })
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    detail = body.get("detail", body) if isinstance(body, dict) else {}
    if r.status_code == 201 or r.status_code == 200:
        check("diagnosis (AI configured) returns structured result", isinstance(body.get("result"), dict), f"id={body.get('id')}")
    else:
        check("diagnosis setup message (no fake diagnosis)", r.status_code == 503 and detail.get("code") == "AI_NOT_CONFIGURED", f"{r.status_code} {detail.get('code')}")

    r = client.get(f"{API}/diagnostics", headers=headers)
    check("history list 200", r.status_code == 200 and isinstance(r.json().get("diagnostics"), list))

    r = client.get(f"{API}/knowledge", headers=headers)
    arts = r.json().get("articles", []) if r.status_code == 200 else []
    check("knowledge articles", r.status_code == 200 and len(arts) >= 9, f"{len(arts)} articles")

    r = client.get(f"{API}/account/export", headers=headers)
    check("personal data export", r.status_code == 200 and isinstance(r.json(), dict), str(r.status_code))

    r = client.post(f"{API}/assistant/chat", headers=headers, json={"messages": [{"role": "user", "content": "What are common signs of a failing phone battery?"}], "language": "en"})
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    detail = body.get("detail", body) if isinstance(body, dict) else {}
    if r.status_code == 200:
        check("assistant (AI configured)", isinstance(body.get("reply"), str) and len(body.get("reply", "")) > 0)
    else:
        check("assistant setup message (no fake answer)", r.status_code == 503 and detail.get("code") == "AI_NOT_CONFIGURED", f"{r.status_code} {detail.get('code')}")

    # Unauthenticated requests must be rejected.
    r = client.get(f"{API}/diagnostics")
    check("history requires auth", r.status_code == 401, str(r.status_code))
    r = client.get(f"{API}/admin/overview", headers=headers)
    check("admin blocked for ordinary user", r.status_code == 403, str(r.status_code))

    # Public share endpoint must not leak unknown tokens.
    r = client.get(f"{API}/shared/reports/not-a-real-token")
    check("unknown share token 404", r.status_code in (404, 410), str(r.status_code))

    # Clean up the throw-away account.
    r = client.request("DELETE", f"{API}/account", headers=headers, json={"password": "SmokeTest2026"})
    if r.status_code not in (200, 204, 422):
        print(f"note: account cleanup returned {r.status_code}")

    failed = [x for x in results if not x[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
