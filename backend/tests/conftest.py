"""Test configuration.

Environment variables are set BEFORE the FastAPI app is imported so the test
suite uses its own temporary SQLite database and storage folder and never
touches the development database or calls paid providers.
"""
from __future__ import annotations

import base64
import io
import os
import tempfile
import uuid
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="sf3d-test-"))
os.environ.update({
    "ENV": "test",
    "DATABASE_URL": "sqlite:///" + (_TMP / "test.db").as_posix(),
    "STORAGE_DIR": str(_TMP / "storage"),
    "JWT_SECRET": "test-only-jwt-secret-not-for-production-4f9c2a",
    "ADMIN_EMAIL": "admin@smartfix3d-test.com",
    "ADMIN_PASSWORD": "AdminTest-2026!",
    "GEMINI_API_KEY": "",
    "GEMINI_BASE_URL": "http://127.0.0.1:9",
    "GEMINI_MODEL": "test-model",
    "AI_TIMEOUT_SECONDS": "5",
    "FRONTEND_URL": "http://127.0.0.1:5173",
})

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.services import ai as ai_service
from app.services import rate_limit

API = "/api/v1"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    rate_limit.reset_limits()
    yield


@pytest.fixture
def register(client):
    def _register(prefix: str = "user", language: str = "en", password: str = "TestPass2026"):
        email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
        r = client.post(
            f"{API}/auth/register",
            json={"email": email, "password": password, "full_name": f"{prefix.title()} Tester", "language": language, "country": "Testland", "accept_terms": True},
            headers={"X-Forwarded-For": f"10.42.{uuid.uuid4().int % 250}.{(uuid.uuid4().int % 250) + 1}"},
        )
        assert r.status_code == 201, r.text
        body = r.json()
        body["password"] = password
        return body
    return _register


@pytest.fixture
def auth():
    def _auth(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}
    return _auth


def db_session():
    return SessionLocal()


def phone_model(client) -> dict:
    r = client.get(f"{API}/catalog/categories")
    assert r.status_code == 200
    cats = r.json()["categories"]
    assert len(cats) == 4
    for c in cats:
        if c["slug"] == "smartphone":
            return c["models"][0]
    raise AssertionError("No smartphone model seeded")


def phone_components(client) -> list[dict]:
    model = phone_model(client)
    return model["components"]


def png_data_url(color=(20, 90, 140), size=(360, 240)) -> str:
    from PIL import Image
    img = Image.new("RGB", size, color)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def ai_payload(components: list[str], **overrides) -> dict:
    payload = {
        "problem": "Possible display or battery issue described by the user",
        "status": "confirmed",
        "confidence": 1.7,
        "summary": "The flickering screen is most consistent with a display assembly or connector problem. This is an estimate, not a physical test.",
        "possible_causes": [
            {"title": "Display cable or connector fault", "explanation": "A drop can loosen the display connector.", "likelihood": "high", "evidence": ["Screen flicker reported after a drop"]},
            {"title": "Display panel damage", "explanation": "Impact can damage the panel layers.", "likelihood": "medium", "evidence": ["Flicker after impact"]},
        ],
        "affected_components": [
            {"component_slug": components[0], "name": "Catalog Component", "relevance": "Likely related to the reported symptom.", "confidence": 1.3},
            {"component_slug": "bogus-not-in-catalog", "name": "Fabricated Component", "relevance": "Should be removed by the backend.", "confidence": 0.99},
        ],
        "observations": [
            {"source": "text", "detail": "The user reports flicker after a small drop."},
            {"source": "knowledge", "detail": "Stored knowledge lists impact and connector faults as common causes of flicker."},
        ],
        "recommended_actions": [
            {"action": "Back up your data and ask an authorized service center to inspect the display connector.", "priority": "soon", "safety_note": None},
            {"action": "Remove the swollen battery yourself and replace it at home.", "priority": "now", "safety_note": None},
        ],
        "follow_up_questions": ["Does the flicker change when brightness changes?"],
        "safety_level": "normal",
        "professional_help_required": False,
        "references": [],
    }
    payload.update(overrides)
    return payload


def install_ai_mock(monkeypatch, payload_fn):
    """Enable AI settings and replace the provider call with a local fixture."""
    settings = ai_service.get_settings()
    monkeypatch.setattr(settings, "gemini_api_key", "test-key-not-real")
    monkeypatch.setattr(settings, "gemini_base_url", "http://127.0.0.1:9")

    def fake_gemini_call(db, user_id, endpoint, system_prompt, user_content, schema, schema_name):
        return payload_fn(endpoint, system_prompt, user_content), {}

    monkeypatch.setattr(ai_service, "_gemini_call", fake_gemini_call)


__all__ = [
    "API", "ai_payload", "db_session", "install_ai_mock", "phone_components", "phone_model", "png_data_url",
]
