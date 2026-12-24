"""Bug report / feedback workflow: creation, ownership, admin review and validation."""
from __future__ import annotations

from conftest import API


def test_bug_report_workflow(client, register, auth, monkeypatch):
    owner = register("reporter")
    other = register("bystander")
    h_owner = auth(owner["access_token"])
    h_other = auth(other["access_token"])
    model = client.get(f"{API}/catalog/categories").json()["categories"][0]["models"][0]

    # Validation: short description is rejected.
    r = client.post(f"{API}/feedback/bug-reports", headers=h_owner, json={"kind": "bug", "title": "Bad", "description": "short", "page": "/lab"})
    assert r.status_code == 422
    r = client.post(f"{API}/feedback/bug-reports", headers=h_owner, json={"kind": "nonsense", "title": "Some bug", "description": "Something is broken here", "page": "/lab"})
    assert r.status_code == 422

    # Unauthenticated requests are rejected.
    r = client.post(f"{API}/feedback/bug-reports", json={"kind": "bug", "title": "Some bug", "description": "Something is broken here"})
    assert r.status_code == 401

    # Owner submits a bug report.
    r = client.post(f"{API}/feedback/bug-reports", headers=h_owner, json={
        "kind": "bug", "title": "3D lab does not rotate", "description": "Dragging the model does nothing on the laptop page.", "page": "/lab?model=4",
    })
    assert r.status_code == 201, r.text
    report = r.json()
    assert report["status"] == "open" and report["kind"] == "bug" and report["page"] == "/lab?model=4"
    rid = report["id"]

    # Owner sees it; another user does not.
    mine = client.get(f"{API}/feedback/bug-reports", headers=h_owner).json()["reports"]
    assert [x["id"] for x in mine] == [rid]
    assert client.get(f"{API}/feedback/bug-reports", headers=h_other).json()["reports"] == []

    # Regular users cannot access admin endpoints.
    assert client.get(f"{API}/admin/bug-reports", headers=h_owner).status_code == 403
    assert client.patch(f"{API}/admin/bug-reports/{rid}", headers=h_owner, json={"status": "resolved", "admin_note": "nope"}).status_code == 403

    # Admin lists, updates status, and the user sees the change.
    login = client.post(f"{API}/auth/login", json={"email": "admin@smartfix3d-test.com", "password": "AdminTest-2026!"})
    assert login.status_code == 200, login.text
    h_admin = auth(login.json()["access_token"])
    r = client.get(f"{API}/admin/bug-reports", headers=h_admin)
    assert r.status_code == 200 and any(x["id"] == rid and x["user_email"] == owner["user"]["email"] for x in r.json()["reports"])
    r = client.patch(f"{API}/admin/bug-reports/{rid}", headers=h_admin, json={"status": "resolved", "admin_note": "Fixed in the next update."})
    assert r.status_code == 200 and r.json()["status"] == "resolved" and r.json()["resolved_at"]
    r = client.patch(f"{API}/admin/bug-reports/999999", headers=h_admin, json={"status": "closed", "admin_note": ""})
    assert r.status_code == 404
    mine = client.get(f"{API}/feedback/bug-reports", headers=h_owner).json()["reports"]
    assert mine[0]["status"] == "resolved" and mine[0]["admin_note"] == "Fixed in the next update."
    overview = client.get(f"{API}/admin/overview", headers=h_admin).json()
    assert "bug_reports_open" in overview
