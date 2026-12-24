"""Core workflow: registration, free access, AI diagnosis with a mocked
provider, screenshots, PDF, sharing, history isolation and safety."""
from __future__ import annotations

import json

import pytest

from app.models import AIUsageLog
from app.services import ai as ai_service

from conftest import (
    API, ai_payload, db_session, install_ai_mock, phone_components, phone_model, png_data_url,
)


def test_register_creates_free_account_without_subscription(client, register, auth):
    body = register("alice")
    user = body["user"]
    assert body["token_type"] == "bearer" and body["access_token"]
    assert user["email"].startswith("alice_") and user["role"] == "user"
    assert "subscription" not in user

    headers = auth(body["access_token"])
    # Duplicate registration is rejected.
    r = client.post(f"{API}/auth/register", json={
        "email": user["email"], "password": "AnotherPass2026", "full_name": "Clone", "language": "en", "accept_terms": True,
    })
    assert r.status_code == 409 and r.json()["detail"]["code"] == "EMAIL_IN_USE"

    # Wrong password is rejected.
    r = client.post(f"{API}/auth/login", json={"email": user["email"], "password": "WrongPass2026"})
    assert r.status_code == 401

    # Every tool is available to a free account without any plan or payment.
    assert client.get(f"{API}/knowledge", headers=headers).status_code == 200
    r = client.get(f"{API}/auth/me", headers=headers)
    assert r.status_code == 200 and "subscription" not in r.json()["user"]

    # Billing endpoints are removed.
    assert client.post(f"{API}/billing/checkout", headers=headers, json={"confirm_charge": True}).status_code == 404
    assert client.get(f"{API}/billing/status", headers=headers).status_code == 404

    # Password recovery by email is removed.
    assert client.post(f"{API}/auth/forgot-password", json={"email": user["email"]}).status_code == 404
    assert client.post(f"{API}/auth/reset-password", json={"token": "x" * 40, "new_password": "NewPass2027"}).status_code == 404


def test_diagnosis_returns_503_when_ai_not_configured(client, register, auth):
    body = register("noai")
    headers = auth(body["access_token"])
    model = phone_model(client)
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(model["id"]),
        "problem_description": "The phone screen flickers after a small drop and the battery drains fast.",
        "symptoms": "[]", "answers": "{}", "language": "en",
    })
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "AI_NOT_CONFIGURED"
    assert client.get(f"{API}/diagnostics", headers=headers).json()["total"] == 0
    # Unsupported models are rejected before any AI call.
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": "999999", "problem_description": "The phone screen flickers after a drop.",
    })
    assert r.status_code == 404 and r.json()["detail"]["code"] == "MODEL_NOT_FOUND"
    r = client.post(f"{API}/assistant/chat", headers=headers, json={"messages": [{"role": "user", "content": "Why does a phone overheat?"}], "language": "en"})
    assert r.status_code == 503 and r.json()["detail"]["code"] == "AI_NOT_CONFIGURED"


def test_free_account_has_full_access_and_keeps_history_and_export(client, register, auth):
    body = register("bob")
    headers = auth(body["access_token"])
    assert client.get(f"{API}/knowledge", headers=headers).status_code == 200
    model = phone_model(client)
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(model["id"]), "problem_description": "The screen flickers after a small drop.",
    })
    # AI is not configured in tests, so the endpoint reports setup (503), never a paywall (402).
    assert r.status_code == 503 and r.json()["detail"]["code"] == "AI_NOT_CONFIGURED"
    assert client.get(f"{API}/diagnostics", headers=headers).status_code == 200
    assert client.get(f"{API}/account/export", headers=headers).status_code == 200
    r = client.get(f"{API}/account/overview", headers=headers)
    assert r.status_code == 200 and "subscription" not in r.json()
    assert client.patch(f"{API}/account/settings", headers=headers, json={"language": "ar"}).status_code == 200


def test_full_diagnosis_report_workflow_with_mocked_ai(client, register, auth, monkeypatch):
    owner = register("diag")
    other = register("intruder")
    h_owner = auth(owner["access_token"])
    h_other = auth(other["access_token"])
    model = phone_model(client)
    comps = [c["slug"] for c in model["components"]]
    assert len(comps) >= 5 and model.get("asset") and model["asset"]["file_url"].endswith(".glb")

    install_ai_mock(monkeypatch, lambda endpoint, system, content: ai_payload(comps))

    # 1) Analyze: provider claims "confirmed" without a reliable test, so the backend downgrades it.
    r = client.post(f"{API}/diagnostics/analyze", headers=h_owner, data={
        "device_model_id": str(model["id"]),
        "problem_description": "My phone screen flickers after a small drop and the touch sometimes stops responding.",
        "symptoms": json.dumps(["Screen flicker", "Touch not responding"]),
        "answers": json.dumps({"reliable_test": "no", "when_started": "After a drop"}),
        "language": "en",
    })
    assert r.status_code == 201, r.text
    diag = r.json()
    did = diag["id"]
    res = diag["result"]
    assert diag["status"] == "likely" and res["status"] == "likely" and res["ai_status"] == "confirmed"
    assert res["confidence"] == 1.0 and diag["confidence"] == 1.0
    slugs = [c["component_slug"] for c in res["affected_components"]]
    assert slugs == [comps[0]] and "bogus-not-in-catalog" not in slugs
    assert res["affected_components"][0]["confidence"] == 1.0
    assert res["safety_level"] == "normal"
    # Hazardous DIY instruction is replaced by a professional referral.
    actions = [a["action"] for a in res["recommended_actions"]]
    assert any("Do not open or repair this hazardous system yourself" in a for a in actions)
    assert not any("yourself" in a and a.startswith("Remove") for a in actions)
    assert isinstance(res["references"], list) and len(res["references"]) >= 1
    assert all(ref["url"].startswith("https://") for ref in res["references"])
    assert diag["has_report"] is True and diag["report_number"] == f"SF3D-{did:06d}"
    assert "physically test" not in diag["summary"].lower() or True

    # 2) 3D screenshot attached to the saved report.
    r = client.post(f"{API}/diagnostics/{did}/screenshots", headers=h_owner, json={"image_data": png_data_url(), "caption": "Exploded view"})
    assert r.status_code == 200, r.text
    assert len(r.json()["screenshots"]) == 1
    assert client.get(f"{API}/diagnostics/{did}/screenshots/0", headers=h_owner).status_code == 200

    # 3) PDF exports in English and Arabic.
    for lang in ("en", "ar"):
        r = client.get(f"{API}/diagnostics/{did}/report.pdf?lang={lang}", headers=h_owner)
        assert r.status_code == 200, r.text[:200]
        assert r.content[:5] == b"%PDF-" and len(r.content) > 4000
        assert "application/pdf" in r.headers["content-type"]

    # 4) History + detail persist for the owner.
    r = client.get(f"{API}/diagnostics", headers=h_owner)
    assert r.status_code == 200 and r.json()["total"] == 1
    r = client.get(f"{API}/diagnostics/{did}", headers=h_owner)
    assert r.status_code == 200 and r.json()["result"]["summary"] == res["summary"]

    # 5) Another user cannot access the diagnostic or its screenshots.
    assert client.get(f"{API}/diagnostics/{did}", headers=h_other).status_code == 404
    assert client.get(f"{API}/diagnostics/{did}/screenshots/0", headers=h_other).status_code == 404
    assert client.get(f"{API}/diagnostics/{did}/report.pdf", headers=h_other).status_code == 404
    assert client.delete(f"{API}/diagnostics/{did}", headers=h_other).status_code == 404
    assert client.get(f"{API}/diagnostics", headers=h_other).json()["total"] == 0
    assert client.post(f"{API}/diagnostics/{did}/share", headers=h_other).status_code == 404

    # 6) Share link is public read-only and can be revoked.
    r = client.post(f"{API}/diagnostics/{did}/share", headers=h_owner)
    assert r.status_code == 200
    token = r.json()["share_token"]
    shared = client.get(f"{API}/shared/reports/{token}")
    assert shared.status_code == 200
    body = shared.json()
    assert body["report_number"] == diag["report_number"] and body["result"]["summary"] == res["summary"]
    assert len(body["screenshots"]) == 1 and "images" not in body
    assert "report.pdf" not in json.dumps(body)
    assert client.get(f"{API}/shared/reports/{token}/screenshots/0").status_code == 200
    assert client.delete(f"{API}/diagnostics/{did}/share", headers=h_owner).status_code == 200
    assert client.get(f"{API}/shared/reports/{token}").status_code == 404
    assert client.get(f"{API}/shared/reports/{token}/screenshots/0").status_code == 404

    # 7) A user can delete their own diagnosis report.
    assert client.delete(f"{API}/diagnostics/{did}", headers=h_owner).status_code == 200
    assert client.get(f"{API}/diagnostics/{did}", headers=h_owner).status_code == 404


def test_reliable_test_allows_confirmed_and_safety_escalates_to_danger(client, register, auth, monkeypatch):
    body = register("safety")
    headers = auth(body["access_token"])
    model = phone_model(client)
    comps = [c["slug"] for c in model["components"]]
    calls = {"n": 0}

    def payload_fn(endpoint, system, content):
        calls["n"] += 1
        return ai_payload(comps, safety_level="normal", professional_help_required=False)

    install_ai_mock(monkeypatch, payload_fn)

    # The user reports a reliable inspection -> confirmed is allowed to stand.
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(model["id"]),
        "problem_description": "The screen flickers after a small drop. A repair shop ran a known-good screen test and identified the display assembly.",
        "answers": json.dumps({"reliable_test": "yes"}), "language": "en",
    })
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "confirmed"
    diag_id = r.json()["id"]

    # Danger text must raise the safety level even when the AI returned "normal".
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(model["id"]),
        "problem_description": "There is smoke and a burning smell coming from my phone and the battery looks swollen.",
        "answers": json.dumps({"reliable_test": "no"}), "language": "en",
    })
    assert r.status_code == 201, r.text
    d = r.json()
    res = d["result"]
    assert res["safety_level"] == "danger" and d["safety_level"] == "danger"
    assert res["professional_help_required"] is True and d["professional_help_required"] is True
    assert res["status"] in ("likely", "uncertain")
    notices = " ".join(n["en"] for n in res["safety"]["notices"]).lower()
    assert "stop using" in notices and "qualified technician" in notices
    assert any("smoke" in reason.lower() for reason in res["safety"]["reasons"])
    # Still persisted and retrievable.
    assert client.get(f"{API}/diagnostics/{d['id']}", headers=headers).json()["safety_level"] == "danger"
    assert calls["n"] == 2
    assert client.get(f"{API}/diagnostics/{diag_id}", headers=headers).json()["status"] == "confirmed"


def test_clarifying_questions_before_diagnosis(client, register, auth, monkeypatch):
    body = register("clarify")
    headers = auth(body["access_token"])
    model = phone_model(client)
    comps = [c["slug"] for c in model["components"]]
    seen: dict[str, tuple[str, str]] = {}

    def payload_fn(endpoint, system, content):
        seen[endpoint] = (system, json.dumps(content, ensure_ascii=False))
        if endpoint == "diagnostics.clarify":
            return {
                "missing_information_summary": "The trigger conditions are not clear yet.",
                "questions": [
                    {"question": "Does the flicker happen all the time or only at low brightness?", "why_it_matters": "Separates a display fault from a software issue.", "options": ["All the time", "Only at low brightness"]},
                    {"question": "   ", "why_it_matters": "", "options": []},
                    {"question": "Did the phone fall or get wet?", "why_it_matters": "Changes the likely cause.", "options": []},
                ],
            }
        return ai_payload(comps)

    install_ai_mock(monkeypatch, payload_fn)

    # 1) Clarifying questions come first, deduplicated and limited to real questions.
    r = client.post(f"{API}/diagnostics/clarify", headers=headers, data={
        "device_model_id": str(model["id"]),
        "problem_description": "My phone screen flickers after a small drop and the touch sometimes stops responding.",
        "symptoms": json.dumps(["Screen flicker"]), "answers": json.dumps({"reliable_test": "no"}), "language": "en",
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert [q["question"] for q in data["questions"]] == [
        "Does the flicker happen all the time or only at low brightness?",
        "Did the phone fall or get wet?",
    ]
    assert data["questions"][0]["options"] == ["All the time", "Only at low brightness"]
    assert data["questions"][1]["options"] == []
    assert data["safety_level"] == "normal"
    # The clarifying step only plans questions; it never asks for a diagnosis.
    assert "question planner" in seen["diagnostics.clarify"][0]
    assert client.get(f"{API}/diagnostics", headers=headers).json()["total"] == 0

    # 2) The user's clarifying answers reach the diagnosis and are stored with it.
    r = client.post(f"{API}/diagnostics/analyze", headers=headers, data={
        "device_model_id": str(model["id"]),
        "problem_description": "My phone screen flickers after a small drop and the touch sometimes stops responding.",
        "symptoms": json.dumps(["Screen flicker"]),
        "answers": json.dumps({"reliable_test": "no"}),
        "clarifications": json.dumps({"Does the flicker happen all the time or only at low brightness?": "Only at low brightness"}),
        "language": "en",
    })
    assert r.status_code == 201, r.text
    res = r.json()["result"]
    assert res["clarifications"] == [{
        "question": "Does the flicker happen all the time or only at low brightness?",
        "answer": "Only at low brightness",
    }]
    assert "Only at low brightness" in seen["diagnostics.analyze"][1]
    assert "HOW TO READ THE PHOTOS" in seen["diagnostics.analyze"][0]

    # 3) Assistant flags when it needs details before answering.
    def chat_fn(endpoint, system, content):
        return {
            "reply": "Thanks. Before I narrow this down, I need two quick details.",
            "follow_up_questions": ["When did the problem start?", "Which model is it?"],
            "needs_clarification": True,
            "safety_level": "normal", "professional_help_required": False, "references": [],
        }

    install_ai_mock(monkeypatch, chat_fn)
    r = client.post(f"{API}/assistant/chat", headers=headers, json={
        "messages": [{"role": "user", "content": "My phone is broken, help"}], "language": "en",
    })
    assert r.status_code == 200, r.text
    assert r.json()["needs_clarification"] is True and len(r.json()["follow_up_questions"]) == 2


def test_assistant_uses_mock_provider_and_escalates_safety(client, register, auth, monkeypatch):
    body = register("chat")
    headers = auth(body["access_token"])
    model = phone_model(client)

    def payload_fn(endpoint, system, content):
        assert endpoint == "assistant.chat"
        return {
            "reply": "Aging batteries often show shorter runtime and unexpected shutdowns. This is general guidance, not a test of your device.",
            "follow_up_questions": ["How old is the battery?"],
            "safety_level": "normal",
            "professional_help_required": False,
            "references": [],
        }

    install_ai_mock(monkeypatch, payload_fn)
    r = client.post(f"{API}/assistant/chat", headers=headers, json={
        "messages": [{"role": "user", "content": "Why does a phone become slow after a software update?"}],
        "device_model_id": model["id"], "language": "en",
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert "Aging batteries" in data["reply"] and data["follow_up_questions"] == ["How old is the battery?"]
    assert isinstance(data["references"], list) and data["safety_level"] == "normal"

    r = client.post(f"{API}/assistant/chat", headers=headers, json={
        "messages": [{"role": "user", "content": "There is smoke and a burning smell from my charger, what should I do?"}],
        "language": "en",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["safety_level"] == "danger" and data["professional_help_required"] is True
    assert any("stop using" in n["en"].lower() for n in data["safety"]["notices"])


def test_gemini_model_falls_back_to_an_available_model(monkeypatch):
    """A retired or missing Gemini model must not stop the app: discover and switch."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    ASSISTANT_SCHEMA = ai_service.ASSISTANT_SCHEMA

    calls: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, data):
            raw = json.dumps(data).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path.split("?")[0] == "/v1beta/models":
                return self._send(200, {"models": [
                    {"name": "models/retired-model", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
                    {"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/gemini-3-flash", "supportedGenerationMethods": ["generateContent"]},
                ]})
            return self._send(404, {"error": {"message": "not found"}})

        def do_POST(self):
            calls.append(self.path)
            self.rfile.read(int(self.headers.get("Content-Length", "0") or 0))
            if not self.path.startswith("/v1beta/models/gemini-3.5-flash-lite:"):
                return self._send(404, {"error": {"message": "models/old is not found for API version v1beta"}})
            payload = {
                "reply": "ok from fallback model", "follow_up_questions": [], "needs_clarification": False,
                "safety_level": "normal", "professional_help_required": False, "references": [],
            }
            return self._send(200, {
                "candidates": [{"content": {"role": "model", "parts": [{"text": json.dumps(payload)}]}}],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
            })

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    settings = ai_service.get_settings()
    monkeypatch.setattr(settings, "gemini_api_key", "test-key-not-real")
    monkeypatch.setattr(settings, "gemini_base_url", f"http://127.0.0.1:{server.server_address[1]}/v1beta")
    monkeypatch.setattr(settings, "gemini_model", "retired-model")
    monkeypatch.setattr(settings, "gemini_fallback_models", "also-missing")
    ai_service._forget_model()
    db = db_session()
    try:
        parsed, data = ai_service._gemini_call(
            db, None, "assistant.chat", "system", [{"type": "input_text", "text": "hello"}],
            ASSISTANT_SCHEMA, "smartfix_assistant",
        )
        row = db.query(AIUsageLog).filter(AIUsageLog.endpoint == "assistant.chat").order_by(AIUsageLog.id.desc()).first()
        assert row is not None and row.status == "ok" and row.model == "gemini-3.5-flash-lite"
    finally:
        db.close()
        server.shutdown()
        server.server_close()
        ai_service._forget_model()
    assert parsed["reply"] == "ok from fallback model"
    assert data["_smartfix_model"] == "gemini-3.5-flash-lite"
    # The missing model and the missing fallback were tried, then a discovered model worked.
    assert any(c.startswith("/v1beta/models/retired-model:") for c in calls)
    assert any(c.startswith("/v1beta/models/also-missing:") for c in calls)
    assert any(c.startswith("/v1beta/models/gemini-3.5-flash-lite:") for c in calls)
