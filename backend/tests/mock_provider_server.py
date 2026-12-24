"""TEST DOUBLE ONLY: local stand-in for Google Gemini API.

Used to exercise the real application end-to-end in a browser without paid
provider keys. It is never imported by the app and must never be deployed or
used in production. Real behaviour requires real provider keys in backend/.env.

Run: .venv/Scripts/python.exe tests/mock_provider_server.py [port]
"""
from __future__ import annotations

import json
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
BACKEND = "http://127.0.0.1:8000/api/v1"
_catalog_model: dict | None = None


def phone_model() -> dict:
    global _catalog_model
    if _catalog_model is None:
        try:
            with urllib.request.urlopen(f"{BACKEND}/catalog/categories", timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for cat in data.get("categories", []):
                if cat.get("slug") == "smartphone" and cat.get("models"):
                    _catalog_model = cat["models"][0]
                    break
        except Exception as exc:
            sys.stderr.write(f"[mock-provider] catalog fetch failed: {exc}\n")
    return _catalog_model or {}


def diagnosis_payload() -> dict:
    model = phone_model()
    comps = model.get("components", [])
    by_slug = {c["slug"]: c for c in comps}
    picks = [by_slug[s] for s in ("display", "battery") if s in by_slug] or comps[:2]
    if not picks:
        picks = [
            {"slug": "display", "name_en": "Display assembly"},
            {"slug": "battery", "name_en": "Lithium-ion battery"},
        ]
    affected = [
        {"component_slug": c["slug"], "name": c["name_en"], "relevance": "Mentioned in reports and linked to the described symptom.", "confidence": 0.78 if i == 0 else 0.54}
        for i, c in enumerate(picks)
    ]
    return {
        "problem": "Possible display assembly or display connection issue after impact",
        "status": "likely",
        "confidence": 0.82,
        "summary": "The flickering screen after a drop is most consistent with a display connection or display assembly problem. Other causes such as a software glitch or battery-related shutdown are also possible. This is an educational estimate from the description only, not a physical test.",
        "possible_causes": [
            {"title": "Loose or damaged display connector", "explanation": "An impact can partially seat or damage the display flex connector.", "likelihood": "high", "evidence": ["Flicker started after a drop", "Touch is intermittent"]},
            {"title": "Display assembly damage", "explanation": "Impact can damage panel layers without visible glass cracks.", "likelihood": "medium", "evidence": ["Flicker follows a drop"]},
            {"title": "Software or brightness control glitch", "explanation": "Firmware problems can also cause flicker, usually without impact.", "likelihood": "low", "evidence": ["Not yet ruled out"]},
        ],
        "affected_components": affected,
        "observations": [
            {"source": "text", "detail": "The user reports screen flicker that started after a drop, with intermittent touch response."},
            {"source": "knowledge", "detail": "Stored knowledge articles list impact-related connector and display assembly faults as common causes of flicker."},
        ],
        "follow_up_questions": ["Does the flicker change when you press gently near the top of the screen?"],
        "recommended_actions": [
            {"action": "Back up your data now, then ask an authorized service center to inspect the display connector and display assembly.", "priority": "soon", "safety_note": None},
            {"action": "Remove the swollen battery yourself to reset the phone.", "priority": "now", "safety_note": None},
        ],
        "safety_level": "normal",
        "professional_help_required": False,
        "references": [],
    }


def assistant_payload(text: str) -> dict:
    lowered = text.lower()
    danger = any(w in lowered for w in ("smoke", "burning", "swollen", "sparks"))
    return {
        "reply": "If you notice smoke, a burning smell or a swollen battery, stop using the device, keep people away and let a qualified technician inspect it. For ordinary symptoms, a careful description of when the problem started helps narrow the cause.",
        "follow_up_questions": ["When did you first notice the problem?"],
        "safety_level": "danger" if danger else "normal",
        "professional_help_required": danger,
        "references": [],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[mock-provider] " + (fmt % args) + "\n")

    def _send(self, code: int, data) -> None:
        raw = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0") or 0)
        return self.rfile.read(length) if length else b""

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok", "mock": True})
        return self._send(404, {"error": {"message": "Unknown mock GET path"}})

    def do_POST(self):
        raw = self._read()
        if self.path.startswith("/v1beta/models/") or self.path.startswith("/v1/models/"):
            body = json.loads(raw.decode("utf-8") or "{}")
            schema = ((body.get("generationConfig") or {}).get("responseSchema") or {})
            required = schema.get("required") or []
            text = json.dumps(body.get("contents", []), ensure_ascii=False)
            if "possible_causes" in required:
                payload = diagnosis_payload()
            elif "questions" in required and "missing_information_summary" in required:
                payload = {
                    "missing_information_summary": "The trigger conditions and what changed before the problem are not clear yet.",
                    "questions": [
                        {"question": "Does the flicker happen all the time or only at low brightness?", "why_it_matters": "This helps separate a display fault from a software issue.", "options": ["All the time", "Only at low brightness", "Not sure"]},
                        {"question": "Did the phone fall or get wet before the problem started?", "why_it_matters": "Impact or liquid changes the most likely cause.", "options": ["It fell", "It got wet", "Neither"]},
                    ],
                }
            else:
                payload = assistant_payload(text)
            return self._send(200, {
                "candidates": [{
                    "content": {"role": "model", "parts": [{"text": json.dumps(payload)}]},
                    "finishReason": "STOP",
                }],
                "usageMetadata": {"promptTokenCount": 640, "candidatesTokenCount": 310, "totalTokenCount": 950},
                "modelVersion": "mock-gemini",
            })
        return self._send(404, {"error": {"message": "Unknown mock POST path"}})


if __name__ == "__main__":
    print(f"Mock provider (TEST DOUBLE) listening on http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
