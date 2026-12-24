"""Live AI check against a running backend with the real Gemini key.

Registers a throw-away account, asks the assistant one app question (Arabic) and
one device question, runs one diagnosis, prints short results, then deletes the
temp account and its diagnostics. Run: .venv/Scripts/python.exe scripts/check_ai_live.py
"""
from __future__ import annotations

import sys
import time
import uuid

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
API = f"{BASE}/api/v1"


def main() -> int:
    client = httpx.Client(timeout=180)
    for _ in range(40):
        try:
            if client.get(f"{API}/health").status_code == 200:
                break
        except Exception:
            pass
        time.sleep(0.5)

    health = client.get(f"{API}/health").json()
    print("health:", {k: health.get(k) for k in ("status", "ai_configured", "ai_provider", "ai_model")})

    email = f"ailive_{uuid.uuid4().hex[:10]}@example.com"
    password = "AiLiveTest2026"
    r = client.post(f"{API}/auth/register", json={
        "email": email, "password": password, "full_name": "AI Live Check", "language": "ar", "country": "IQ", "accept_terms": True,
    })
    if r.status_code != 201:
        print("register failed:", r.status_code, r.text[:300])
        return 1
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    models = [m for c in client.get(f"{API}/catalog/categories").json()["categories"] for m in c["models"]]
    phone = next(m for m in models if m["category_slug"] == "smartphone")
    fridge = next(m for m in models if m["category_slug"] == "refrigerator")

    kb = client.get(f"{API}/knowledge?limit=50", headers=headers)
    if kb.status_code == 200:
        arts = kb.json().get("articles", [])
        ref_total = sum(len(a.get("references", [])) for a in arts)
        print("knowledge:", len(arts), "articles,", ref_total, "references")
    else:
        print("knowledge: HTTP", kb.status_code, kb.text[:200])

    for label, payload in [
        ("assistant app question (ar)", {"messages": [{"role": "user", "content": "كيف أستخدم المختبر ثلاثي الأبعاد وكيف أبلّغ عن مشكلة؟"}], "language": "ar"}),
        ("assistant device question (en)", {"messages": [{"role": "user", "content": "My iPhone 13 battery drains fast and gets hot while charging. What should I check first?"}], "device_model_id": phone["id"], "language": "en"}),
        ("assistant new knowledge question (ar)", {"messages": [{"role": "user", "content": "الثلاجة عندي يها تسريب ماء من الأسفل وصقيع بالمجمد، شنو السبب؟"}], "device_model_id": fridge["id"], "language": "ar"}),
        ("assistant new knowledge question (en)", {"messages": [{"role": "user", "content": "My phone fell in water and now it shows a liquid alert in the charging port. What should I do?"}], "device_model_id": phone["id"], "language": "en"}),
    ]:
        r = client.post(f"{API}/assistant/chat", headers=headers, json=payload)
        if r.status_code != 200:
            print(f"{label}: HTTP {r.status_code} {r.text[:400]}")
            continue
        body = r.json()
        refs = [ref.get("article_slug") or ref.get("title") for ref in body.get("references", [])]
        print(f"{label}: HTTP 200, safety={body.get('safety_level')}, refs={refs}, reply={body.get('reply', '')[:500]!r}")

    import io

    from PIL import Image

    img = Image.new("RGB", (320, 180), (25, 35, 45))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    desc = "My phone screen flickers after a small drop and the touch sometimes stops responding."
    r = client.post(f"{API}/diagnostics/clarify", headers=headers, data={
        "device_model_id": str(phone["id"]), "problem_description": desc,
        "symptoms": '["Screen flicker","Touch not responding"]',
        "answers": '{"reliable_test":"no","onset":"just_started","pattern":"recent_change"}', "language": "en",
    }, files={"images": ("screen.png", buf.getvalue(), "image/png")})
    clarifications: dict[str, str] = {}
    if r.status_code == 200:
        qs = r.json().get("questions", [])
        print("clarify (with image): HTTP 200, questions=", len(qs), "safety=", r.json().get("safety_level"))
        for q in qs:
            print("  Q:", q["question"], "| options:", q.get("options"))
        if qs:
            clarifications[qs[0]["question"]] = (qs[0].get("options") or ["All the time"])[0]
    else:
        print("clarify: HTTP", r.status_code, r.text[:400])

    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(phone["id"]),
        "problem_description": desc,
        "symptoms": '["Screen flicker","Touch not responding"]',
        "answers": '{"reliable_test":"no","when_started":"After a drop"}',
        "clarifications": __import__("json").dumps(clarifications),
        "language": "en",
    }, files={"images": ("screen.png", buf.getvalue(), "image/png")})
    if r.status_code == 201:
        body = r.json()
        res = body["result"]
        print("diagnosis (with image): HTTP 201, status=", body["status"], "confidence=", body["confidence"], "provider=", body["provider"], "model=", body["model_used"], "images=", len(body.get("images", [])))
        print("  summary:", str(res.get("summary", ""))[:400])
        print("  observations:", [(o.get("source"), str(o.get("detail", ""))[:120]) for o in res.get("observations", [])][:3])
        print("  components:", [c.get("component_slug") for c in res.get("affected_components", [])])
        print("  clarifications stored:", res.get("clarifications"))
        print("  image observations:", [str(o.get("detail", ""))[:160] for o in res.get("observations", []) if o.get("source") == "image"][:2])
        print("  safety:", res.get("safety_level"), "actions:", len(res.get("recommended_actions", [])))
        print("  references:", [ref.get("article_slug") for ref in res.get("references", [])][:5])
        client.delete(f"{API}/diagnostics/{body['id']}", headers=headers)
    else:
        print("diagnosis: HTTP", r.status_code, r.text[:400])

    client.request("DELETE", f"{API}/account", headers=headers, json={"password": password})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
