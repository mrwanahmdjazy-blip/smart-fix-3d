"""Admin role control, account management and safety service unit tests."""
from __future__ import annotations

from app.services.safety import classify_safety, sanitize_actions

from conftest import API, phone_model


def test_admin_role_guard_and_dashboard(client, register, auth):
    user = register("normaluser")
    h_user = auth(user["access_token"])
    assert client.get(f"{API}/admin/overview", headers=h_user).status_code == 403
    assert client.get(f"{API}/admin/users", headers=h_user).status_code == 403
    assert client.post(f"{API}/admin/knowledge", headers=h_user, json={"slug": "x"}).status_code == 403
    assert client.post(f"{API}/admin/models", headers=h_user, json={}).status_code == 403

    r = client.post(f"{API}/auth/login", json={"email": "admin@smartfix3d-test.com", "password": "AdminTest-2026!"})
    assert r.status_code == 200, r.text
    admin = r.json()
    assert admin["user"]["role"] == "admin"
    h_admin = auth(admin["access_token"])

    r = client.get(f"{API}/admin/overview", headers=h_admin)
    assert r.status_code == 200, r.text
    ov = r.json()
    for key in ("users_total", "diagnostics_total", "ai_calls_30d", "ai_configured", "bug_reports_open", "recent_errors", "server_time"):
        assert key in ov
    for gone in ("subscription_states", "revenue_cents", "webhooks_failed", "payments_configured"):
        assert gone not in ov
    assert ov["users_total"] >= 1

    r = client.get(f"{API}/admin/users", headers=h_admin)
    assert r.status_code == 200 and r.json()["total"] >= 1
    assert "subscription" not in r.json()["users"][0]
    assert client.get(f"{API}/admin/knowledge", headers=h_admin).status_code == 200
    r = client.get(f"{API}/admin/assets", headers=h_admin)
    assert r.status_code == 200 and len(r.json()["assets"]) >= 4
    # Asset validation works on the seeded GLB files.
    asset_id = r.json()["assets"][0]["id"]
    r = client.post(f"{API}/admin/assets/{asset_id}/validate", headers=h_admin)
    assert r.status_code == 200 and r.json()["ok"] is True
    assert client.get(f"{API}/admin/payments", headers=h_admin).status_code == 404
    assert client.get(f"{API}/admin/audit", headers=h_admin).status_code == 200
    assert client.get(f"{API}/admin/ai-usage", headers=h_admin).status_code == 200


def test_account_profile_favorites_saved_devices_export_and_delete(client, register, auth):
    body = register("account")
    headers = auth(body["access_token"])
    model = phone_model(client)

    r = client.patch(f"{API}/account/profile", headers=headers, json={"full_name": "Updated Name", "country": "Egypt"})
    assert r.status_code == 200, r.text
    assert r.json()["profile"]["full_name"] == "Updated Name" and r.json()["profile"]["country"] == "Egypt"

    r = client.patch(f"{API}/account/settings", headers=headers, json={"language": "ar", "notifications_enabled": False})
    assert r.status_code == 200
    assert r.json()["profile"]["language"] == "ar" and r.json()["profile"]["notifications_enabled"] is False

    r = client.post(f"{API}/account/favorites/{model['id']}", headers=headers)
    assert r.status_code == 201
    r = client.post(f"{API}/account/saved-devices", headers=headers, json={"device_model_id": model["id"], "nickname": "My phone", "serial_note": "SN-TEST"})
    assert r.status_code == 201
    saved_id = r.json()["id"] if "id" in r.json() else r.json().get("saved_device", {}).get("id")
    assert saved_id
    ov = client.get(f"{API}/account/overview", headers=headers).json()
    assert len(ov["favorites"]) == 1 and len(ov["saved_devices"]) == 1
    assert "subscription" not in ov

    r = client.get(f"{API}/account/export", headers=headers)
    assert r.status_code == 200
    exported = r.json()
    assert exported["account"]["email"] == body["user"]["email"]
    assert "smart-fix-3d-export" in r.headers.get("content-disposition", "")
    for key in ("account", "profile", "diagnostics", "favorites", "saved_devices", "notifications"):
        assert key in exported
    assert "subscription" not in exported and "payments" not in exported
    assert len(exported["favorites"]) == 1 and len(exported["saved_devices"]) == 1

    assert client.delete(f"{API}/account/saved-devices/{saved_id}", headers=headers).status_code == 200
    assert client.delete(f"{API}/account/favorites/{model['id']}", headers=headers).status_code == 200

    # Deleting requires typed confirmation and the correct password.
    r = client.request("DELETE", f"{API}/account", headers=headers, json={"password": body["password"], "confirmation": "delete"})
    assert r.status_code == 422
    r = client.request("DELETE", f"{API}/account", headers=headers, json={"password": "WrongPass2026", "confirmation": "DELETE"})
    assert r.status_code == 400
    r = client.request("DELETE", f"{API}/account", headers=headers, json={"password": body["password"], "confirmation": "DELETE"})
    assert r.status_code == 200
    # Old token no longer works and credentials are gone.
    assert client.get(f"{API}/account/overview", headers=headers).status_code == 401
    r = client.post(f"{API}/auth/login", json={"email": body["user"]["email"], "password": body["password"]})
    assert r.status_code == 401


def test_safety_service_unit_rules():
    danger = classify_safety("My phone battery is swollen and there is a burning smell", ["lithium_battery"], ai_level="normal", ai_professional_help=False)
    assert danger.level == "danger" and danger.professional_help_required is True
    assert any("swollen" in r for r in danger.reasons)
    assert danger.notices and "stop using" in danger.notices[0]["en"].lower()
    assert danger.notices[0]["ar"]

    caution = classify_safety("The laptop does not turn on", ["high_voltage"], ai_level="normal", ai_professional_help=False)
    assert caution.level == "caution" and caution.professional_help_required is True
    assert any("high" in r.lower() for r in caution.reasons)

    normal = classify_safety("The speaker crackles at high volume", ["speaker"], ai_level="normal", ai_professional_help=False)
    assert normal.level == "normal"
    assert any("not a physical test" in n["en"] for n in normal.notices)

    arabic = classify_safety("يوجد دخان ورائحة حريق في الجهاز", [], ai_level="normal", ai_professional_help=False)
    assert arabic.level == "danger" and arabic.professional_help_required is True
    assert any("دخان" in r or "حريق" in r for r in arabic.reasons_ar)

    # AI cannot lower a level already raised by rules.
    lowered = classify_safety("smoke and sparks", [], ai_level="normal", ai_professional_help=False)
    assert lowered.level == "danger"

    sanitized = sanitize_actions([
        {"action": "Open the power supply and discharge the capacitor with a screwdriver.", "priority": "soon", "safety_note": None},
        {"action": "Replace the swollen battery at home.", "priority": "now", "safety_note": None},
        {"action": "Back up your data before service.", "priority": "routine", "safety_note": None},
        {"action": "افتح مصدر الطاقة واستبدل المكثف بنفسك.", "priority": "soon", "safety_note": None},
    ])
    assert len(sanitized) == 4
    assert all(a["action"].startswith("Do not open or repair this hazardous system yourself") for a in sanitized[:2])
    assert sanitized[2]["action"] == "Back up your data before service."
    assert sanitized[3]["action"].startswith("Do not open or repair this hazardous system yourself")
    assert all(a["priority"] == "now" and a["safety_note"] for a in sanitized[:2])
    # Never returns an empty action list.
    assert len(sanitize_actions([])) == 1
