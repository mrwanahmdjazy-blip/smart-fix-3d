from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from typing import Any

import httpx
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import AIUsageLog, Component, DeviceModel, KnowledgeArticle
from ..schemas import AIAssistantOutput, AIClarifyOutput, AIDiagnosisOutput, DiagnosisResult
from .retrieval import (
    base_score as _base_score,
    hard_case_notes,
    learned_scores,
    normalize as _normalize,
    tokens as _tokens,
)


class AIConfigurationError(RuntimeError):
    pass


class AIProviderError(RuntimeError):
    pass


APP_GUIDE = """APP GUIDE - SMART FIX 3D (use this for every question about the application itself):
- SMART FIX 3D is an educational, AI-assisted technical diagnostic platform with an interactive 3D laboratory. It supports English (LTR) and Arabic (RTL). The user can switch language from the top bar or Settings.
- Main pages in the sidebar:
  1. Home: dashboard with recent diagnostics, recent/favorite devices and notifications.
  2. Diagnose: choose a supported device model, describe the problem, select symptoms, answer the diagnostic questions and optionally add up to 4 photos (JPG/PNG/WebP, each 5 MB or less). Before the analysis, the AI asks 2 to 4 short clarifying questions with quick answer options. The user can answer them for a more accurate result, or skip them and analyze directly. The analysis returns: a summary, possible causes with likelihood and evidence, a confidence estimate from 0 to 1, affected components, observations, safe recommended actions, follow-up questions and a safety level. "Confirmed" is allowed only when the user reports a reliable test; otherwise the result stays "likely" or "uncertain".
  3. 3D Laboratory: interactive 3D view of the selected device with six modes: Normal, Exploded, Cutaway, X-Ray, Internal and Isolate. Drag to rotate, use the mouse wheel or pinch to zoom, pan, reset camera, go fullscreen and use camera presets. Click a component to see its name, function, specs and related components. When opened from a diagnosis, suspected components are highlighted. The 3D models are original representative educational models, not manufacturer CAD, so internal layout may differ from a real unit.
  4. Device Library: browse supported categories, models, previews and components; save favorites and saved devices (with nickname and serial note).
  5. Knowledge Center: bilingual reference articles by category (battery aging, displays, charging, liquid in the phone port, laptop cooling and power, laptop display flicker, desktop power supply, car cooling/brakes, car battery and starting, refrigerator cooling, water leaks/frost/noise, electrical safety and app guides).
  6. Diagnostic History: all saved reports. Open a report to view details, add up to 4 3D screenshots, export a PDF report in English or Arabic, create or revoke a read-only share link, compare diagnostics and delete reports.
  7. AI Assistant: chat about supported devices, components, safe next steps and how to use SMART FIX 3D. The user can optionally select a device model as context. Chat messages are not saved to diagnostic history.
  8. Profile: edit name and country, export personal data and delete the account.
  9. Settings: switch language, notification reminders, change password, privacy notes and system status (backend, AI provider).
  10. Report a Problem (sidebar "Report a Problem" / "إبلاغ عن مشكلة"): a form where the user chooses the type (Bug, Suggestion or Other), writes a title and a description, and the current page is attached automatically. Users can see their own reports and status (Open, In review, Resolved, Closed). Administrators review reports in the Admin Console. If a user reports a bug or glitch in the application, tell them to send it from the Report a Problem page so the team can track it.
  11. Admin Console (visible only to administrator accounts): overview metrics, users, diagnostics quality review, AI usage, knowledge management, 3D assets and bug reports.
- Access: SMART FIX 3D is free. Every feature and page is available to every registered account with no trial, subscription, card or payment.
- Accounts: users register with email and password (at least 8 characters with letters and numbers). The first administrator account is created by the project owner; never reveal or guess administrator credentials, passwords or secrets.
- Supported catalog: smartphones, laptops, computers, cars and refrigerators. Only the listed supported models are covered; the exact model list is provided below. The 3D asset for each category is a representative educational model.
- Privacy and safety: uploaded photos are private to the account; shared report links are optional and read-only. The app is an educational assistant and never replaces a qualified technician. Hazardous systems (high voltage, mains power, lithium batteries, fuel/gas, refrigerants, brakes, steering, airbags, microwave high-voltage parts) are always referred to a qualified technician.
- Never invent pages, buttons, prices or features that are not listed in this guide. If something is not covered, say it is not known and suggest the Report a Problem page."""


STYLE_GUIDE = """WRITING STYLE (apply to every natural-language field):
- Write like an experienced, friendly repair technician explaining to a real person: calm, clear, respectful and practical. No robotic phrasing, no filler, no repeated sentences.
- Use short sentences and common words. Explain any technical term in a few simple words the first time you use it.
- Be specific to this device and this user's problem. Avoid generic advice that would fit any device.
- Arabic: write clear, natural Modern Standard Arabic (فصحى بسيطة) that any Arabic speaker can understand. Do not mix English words unless the technical term has no common Arabic equivalent; then write the Arabic term and the English word in parentheses. Use correct punctuation and spacing.
- English: plain, professional English. Use the requested language for every field.
"""


def _json_schema(model: type) -> dict[str, Any]:
    schema = model.model_json_schema()
    schema.pop("$defs", None)
    schema.pop("title", None)
    return schema


DIAGNOSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "problem", "status", "confidence", "summary", "possible_causes", "affected_components",
        "observations", "recommended_actions", "follow_up_questions", "safety_level",
        "professional_help_required", "references",
    ],
    "properties": {
        "problem": {"type": "string"},
        "status": {"type": "string", "enum": ["confirmed", "likely", "uncertain"]},
        "confidence": {"type": "number"},
        "summary": {"type": "string"},
        "possible_causes": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["title", "explanation", "likelihood", "evidence"],
                "properties": {
                    "title": {"type": "string"},
                    "explanation": {"type": "string"},
                    "likelihood": {"type": "string", "enum": ["high", "medium", "low"]},
                    "evidence": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "affected_components": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["component_slug", "name", "relevance", "confidence"],
                "properties": {
                    "component_slug": {"type": "string"},
                    "name": {"type": "string"},
                    "relevance": {"type": "string"},
                    "confidence": {"type": "number"},
                },
            },
        },
        "observations": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["source", "detail"],
                "properties": {
                    "source": {"type": "string", "enum": ["text", "image", "knowledge"]},
                    "detail": {"type": "string"},
                },
            },
        },
        "recommended_actions": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["action", "priority", "safety_note"],
                "properties": {
                    "action": {"type": "string"},
                    "priority": {"type": "string", "enum": ["now", "soon", "routine"]},
                    "safety_note": {"type": ["string", "null"]},
                },
            },
        },
        "follow_up_questions": {"type": "array", "items": {"type": "string"}},
        "safety_level": {"type": "string", "enum": ["normal", "caution", "danger"]},
        "professional_help_required": {"type": "boolean"},
        "references": {"type": "array", "items": {"type": "string"}},
    },
}

ASSISTANT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["reply", "follow_up_questions", "safety_level", "professional_help_required", "references", "needs_clarification"],
    "properties": {
        "reply": {"type": "string"},
        "follow_up_questions": {"type": "array", "items": {"type": "string"}},
        "needs_clarification": {"type": "boolean"},
        "safety_level": {"type": "string", "enum": ["normal", "caution", "danger"]},
        "professional_help_required": {"type": "boolean"},
        "references": {"type": "array", "items": {"type": "string"}},
    },
}

CLARIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["questions", "missing_information_summary"],
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["question", "why_it_matters", "options"],
                "properties": {
                    "question": {"type": "string"},
                    "why_it_matters": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "missing_information_summary": {"type": "string"},
    },
}


def _to_gemini_schema(value: Any) -> Any:
    """Convert JSON Schema to the OpenAPI subset accepted by Gemini responseSchema."""
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        raw_type = value.get("type")
        if isinstance(raw_type, list):
            non_null = [t for t in raw_type if t != "null"]
            if len(non_null) == 1:
                out["type"] = str(non_null[0]).upper()
            elif non_null:
                out["type"] = [str(t).upper() for t in non_null]
            if "null" in raw_type:
                out["nullable"] = True
        elif isinstance(raw_type, str):
            out["type"] = raw_type.upper()
        for key, item in value.items():
            if key in ("type", "additionalProperties", "$defs", "$schema", "title", "default"):
                continue
            if key == "properties" and isinstance(item, dict):
                out["properties"] = {k: _to_gemini_schema(v) for k, v in item.items()}
            elif key == "items":
                out["items"] = _to_gemini_schema(item)
            else:
                out[key] = item
        return out
    if isinstance(value, list):
        return [_to_gemini_schema(v) for v in value]
    return value


def _extract_output_text(data: dict[str, Any]) -> str:
    parts: list[str] = []
    for candidate in data.get("candidates", []) or []:
        content = candidate.get("content") or {}
        for part in content.get("parts", []) or []:
            if isinstance(part.get("text"), str) and not part.get("thought"):
                parts.append(part["text"])
        if parts:
            break
    if not parts:
        blocked = (data.get("promptFeedback") or {}).get("blockReason")
        if blocked:
            raise AIProviderError(f"The AI provider blocked the request ({blocked}).")
        raise AIProviderError("The AI provider returned no text output.")
    text = "\n".join(parts).strip()
    # Defensive: strip markdown code fences if the model wraps the JSON.
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


_MODEL_CACHE_TTL = 600.0
_model_cache: dict[str, Any] = {"model": None, "at": 0.0}
_model_lock = threading.Lock()
# Model names that are not chat/reasoning models and must not be selected.
_BLOCKED_MODEL_PARTS = (
    "embed", "aqa", "imagen", "veo", "tts", "audio", "image", "live", "native",
    "computer-use", "robotics", "learnlm", "deep-research", "antigravity",
    "nano-banana", "transcribe", "omni", "gemma", "lyria",
)
# Statuses that mean "this model is busy / temporarily unavailable"; another model may answer.
_RETRYABLE_STATUS = (429, 500, 502, 503, 504)
# How many model requests run at the same time when the provider is overloaded.
_RACE_WIDTH = 5

def _active_model_file():
    return get_settings().storage_dir / ".active_model"



def _configured_model() -> str:
    return (get_settings().gemini_model or "").strip()


def _cached_model() -> str | None:
    with _model_lock:
        name = _model_cache.get("model")
        at = float(_model_cache.get("at", 0.0) or 0.0)
    if name and (time.monotonic() - at) < _MODEL_CACHE_TTL:
        return str(name)
    if not name:
        # After a backend restart, reuse the last model that answered so the first
        # request does not have to search through overloaded models again.
        try:
            path = _active_model_file()
            if path.is_file():
                fresh = time.time() - path.stat().st_mtime < _MODEL_CACHE_TTL
                saved = path.read_text(encoding="utf-8").strip()
                if fresh and saved:
                    with _model_lock:
                        _model_cache["model"] = saved
                        _model_cache["at"] = time.monotonic()
                    return saved
        except OSError:
            pass
    return None


def _remember_model(name: str) -> None:
    with _model_lock:
        _model_cache["model"] = name
        _model_cache["at"] = time.monotonic()
    try:
        _active_model_file().write_text(name, encoding="utf-8")
    except OSError:
        pass


def _forget_model(name: str | None = None) -> None:
    with _model_lock:
        if name is None or _model_cache.get("model") == name:
            _model_cache["model"] = None
            _model_cache["at"] = 0.0
    try:
        path = _active_model_file()
        if name is None or (path.is_file() and path.read_text(encoding="utf-8").strip() == name):
            path.unlink(missing_ok=True)
    except OSError:
        pass


def active_model_name() -> str:
    """The model the app will try first right now (cached working model or configured one)."""
    return _cached_model() or _configured_model()


def _preferred_fallbacks() -> list[str]:
    raw = getattr(get_settings(), "gemini_fallback_models", "") or ""
    return [item.strip() for item in raw.split(",") if item.strip()]


def _discover_models(settings: Any) -> list[str]:
    """Ask the provider for the models that are currently available for generateContent."""
    base = settings.gemini_base_url.rstrip("/")
    headers = {"x-goog-api-key": settings.gemini_api_key}
    entries: list[dict[str, Any]] = []
    token = ""
    try:
        with httpx.Client(timeout=min(float(settings.ai_timeout_seconds or 20.0), 20.0)) as client:
            for _ in range(4):
                params: dict[str, Any] = {"pageSize": 1000}
                if token:
                    params["pageToken"] = token
                resp = client.get(base + "/models", headers=headers, params=params)
                if resp.status_code >= 400:
                    break
                body = resp.json()
                entries.extend(body.get("models") or [])
                token = str(body.get("nextPageToken") or "")
                if not token:
                    break
    except (httpx.HTTPError, ValueError):
        return []
    return _rank_model_names(entries)


def _model_sort_key(name: str) -> tuple[int, float, str]:
    """Prefer fast, cheap, newest chat models: flash-lite, then flash, then other, then pro."""
    low = name.lower()
    if "flash-lite" in low:
        tier = 0
    elif "flash" in low:
        tier = 1
    elif "pro" in low:
        tier = 3
    else:
        tier = 2
    match = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
    version = float(match.group(1)) if match else 0.0
    return (tier, -version, low)


def _rank_model_names(entries: list[dict[str, Any]]) -> list[str]:
    stable: list[str] = []
    experimental: list[str] = []
    for entry in entries:
        name = str(entry.get("name", "")).split("/")[-1].strip()
        low = name.lower()
        if not low.startswith("gemini"):
            continue
        methods = entry.get("supportedGenerationMethods") or []
        if methods and "generateContent" not in methods:
            continue
        if any(part in low for part in _BLOCKED_MODEL_PARTS):
            continue
        bucket = experimental if ("preview" in low or "exp" in low or "latest" in low) else stable
        if name not in stable and name not in experimental:
            bucket.append(name)
    stable.sort(key=_model_sort_key)
    experimental.sort(key=_model_sort_key)
    return stable + experimental


def _provider_error_message(response: httpx.Response) -> str:
    message = "AI provider request failed."
    try:
        err = response.json().get("error", {})
        if isinstance(err, dict) and err.get("message"):
            message = f"AI provider error ({response.status_code}): {str(err['message'])[:300]}"
    except Exception:
        pass
    return message


def _is_model_unavailable(response: httpx.Response) -> bool:
    """True when the request failed because this model is missing, retired or unsupported."""
    if response.status_code == 404:
        return True
    if response.status_code not in (400, 403):
        return False
    text = _provider_error_message(response).lower()
    if any(marker in text for marker in (
        "not found", "does not exist", "no longer available", "deprecated", "invalid model",
        "unknown model", "model not supported", "not supported for generatecontent", "is not supported",
    )) and "model" in text:
        return True
    return False


def _gemini_call(
    db: Session,
    user_id: str | None,
    endpoint: str,
    system_prompt: str,
    user_content: list[dict[str, Any]],
    schema: dict[str, Any],
    schema_name: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    settings = get_settings()
    if not settings.ai_configured:
        raise AIConfigurationError(
            "The AI provider is not configured. Set GEMINI_API_KEY on the backend, then restart it. No diagnosis was generated."
        )
    started = time.perf_counter()
    parts: list[dict[str, Any]] = []
    for item in user_content:
        if item.get("type") == "input_image":
            data_url = str(item.get("image_url", ""))
            header, _, encoded = data_url.partition(",")
            mime = header.split(";")[0].replace("data:", "") or "image/jpeg"
            if encoded:
                parts.append({"inlineData": {"mimeType": mime, "data": encoded}})
        else:
            text = str(item.get("text", ""))
            if text:
                parts.append({"text": text})
    payload: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": _to_gemini_schema(schema),
            "temperature": 0.4 if endpoint == "assistant.chat" else 0.2,
            "maxOutputTokens": 6144,
        },
    }
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    base = settings.gemini_base_url.rstrip("/")

    # Try the cached working model, then the configured model, then known fallbacks.
    # If the model id is missing/retired, ask the provider which models are available
    # and continue with those, so a retired model never stops the application.
    candidates: list[str] = []
    for name in [_cached_model() or "", _configured_model()] + _preferred_fallbacks():
        if name and name not in candidates:
            candidates.append(name)
    tried: set[str] = set()
    discovered: list[str] | None = None
    used_model = ""
    response: httpx.Response | None = None
    last_message = "No available AI model could be used."

    budget = float(settings.ai_timeout_seconds or 90.0)
    # Total wait for the provider is capped so a busy provider never hangs the app.
    deadline = started + max(budget, 60.0)

    def post_model(client: httpx.Client, name: str, timeout: float):
        try:
            return client.post(
                base + "/models/" + name + ":generateContent",
                headers=headers, json=payload, timeout=timeout,
            ), None
        except httpx.HTTPError as exc:
            return None, exc

    try:
        client = httpx.Client(timeout=budget)
        pool = ThreadPoolExecutor(max_workers=_RACE_WIDTH)
        pending: dict[Any, str] = {}
        discovery_done = False
        unavailable = False
        unreachable = 0
        got_answer = False
        fatal: str | None = None

        def submit_next() -> None:
            """Keep a few model requests in flight so slow or busy models never block."""
            while candidates and len(pending) < _RACE_WIDTH:
                left = deadline - time.perf_counter()
                if left <= 1.0:
                    return
                name = candidates.pop(0)
                if not name or name in tried:
                    continue
                first_round = not tried
                tried.add(name)
                timeout = min(budget, left) if first_round else min(budget, 45.0, left)
                pending[pool.submit(post_model, client, name, timeout)] = name

        try:
            submit_next()
            while pending and response is None and fatal is None:
                left = deadline - time.perf_counter()
                if left <= 0:
                    break
                done, _ = wait(list(pending), timeout=left, return_when=FIRST_COMPLETED)
                if not done:
                    break
                for fut in done:
                    name = pending.pop(fut)
                    if fut.cancelled():
                        continue
                    resp, exc = fut.result()
                    if exc is not None or resp is None:
                        if isinstance(exc, httpx.ConnectTimeout | httpx.ConnectError):
                            unreachable += 1
                        last_message = "The AI model did not answer in time."
                        continue
                    got_answer = True
                    if resp.status_code < 400:
                        response = resp
                        used_model = name
                        _remember_model(name)
                        break
                    last_message = _provider_error_message(resp)
                    if _is_model_unavailable(resp):
                        _forget_model(name)
                        unavailable = True
                    elif resp.status_code in _RETRYABLE_STATUS:
                        # This model is busy or rate-limited right now; the other
                        # requests in flight or the next candidates may still answer.
                        continue
                    else:
                        fatal = last_message
                        break
                if response is not None or fatal is not None:
                    break
                if unavailable and not discovery_done:
                    discovery_done = True
                    discovered = _discover_models(settings)
                    if discovered:
                        # Continue with the provider's own ranked list of models that exist.
                        candidates = [c for c in discovered if c not in tried] + [c for c in candidates if c not in discovered]
                if unreachable and not got_answer and not pending and time.perf_counter() < deadline:
                    raise AIProviderError("Could not reach the AI provider. Check the network and try again.")
                submit_next()
            if fatal is not None:
                raise AIProviderError(fatal)
            if response is None or response.status_code >= 400 or not used_model:
                message = "All AI models are busy right now. Please try again in a minute."
                if last_message.startswith("AI provider error"):
                    message += " " + last_message
                raise AIProviderError(message)
        finally:
            for fut in pending:
                fut.cancel()
            # Do not wait for losing requests; they end on their own timeout.
            pool.shutdown(wait=False, cancel_futures=True)
            client.close()
        data = response.json()
        raw_text = _extract_output_text(data)
        parsed = json.loads(raw_text)
        usage = data.get("usageMetadata", {}) or {}
        log = AIUsageLog(user_id=user_id, endpoint=endpoint, provider="gemini", model=used_model)
        log.status = "ok"
        log.input_tokens = int(usage.get("promptTokenCount", 0) or 0)
        log.output_tokens = int((usage.get("candidatesTokenCount", 0) or 0) + (usage.get("thoughtsTokenCount", 0) or 0))
        log.latency_ms = int((time.perf_counter() - started) * 1000)
        db.add(log)
        db.commit()
        out = dict(data) if isinstance(data, dict) else {}
        out["_smartfix_model"] = used_model
        return parsed, out
    except (AIProviderError, json.JSONDecodeError, ValidationError, httpx.HTTPError) as exc:
        if isinstance(exc, httpx.HTTPError):
            error_message = "Could not reach the AI provider. Check the network and try again."
        elif isinstance(exc, AIProviderError):
            error_message = str(exc)
        else:
            error_message = "The AI provider returned an invalid structured response."
        log = AIUsageLog(user_id=user_id, endpoint=endpoint, provider="gemini", model=used_model or (sorted(tried)[-1] if tried else _configured_model()))
        log.status = "error"
        log.error = error_message[:800]
        log.latency_ms = int((time.perf_counter() - started) * 1000)
        db.add(log)
        db.commit()
        if isinstance(exc, AIProviderError):
            raise
        raise AIProviderError(error_message) from exc


def retrieve_knowledge(db: Session, query: str, category_slug: str = "", limit: int = 4) -> list[KnowledgeArticle]:
    articles = db.query(KnowledgeArticle).filter(KnowledgeArticle.published.is_(True)).all()
    q_tokens = _tokens(query)
    # Optional weights learned offline on hard cases (storage/retrieval_model.json).
    learned = learned_scores(q_tokens)
    scored: list[tuple[float, KnowledgeArticle]] = []
    for article in articles:
        score = _base_score(q_tokens, article, category_slug)
        if learned:
            score += learned.get(article.slug, 0.0)
        scored.append((score, article))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [a for score, a in scored[:limit] if score > 0][:limit]


def _hard_case_block(query: str, category_slug: str, language: str) -> str:
    """Expert notes from the trained hard-case memory, matched to the current query."""
    notes = hard_case_notes(query, category_slug, language, limit=2)
    if not notes:
        return ""
    return (
        "\n\nTRAINED HARD-CASE NOTES (similar expert cases from the trained hard-case memory; "
        "use them as reasoning hints only, never as confirmed facts for this device):\n" + notes
    )


def _knowledge_context(articles: list[KnowledgeArticle], language: str) -> str:
    blocks: list[str] = []
    for a in articles:
        title = a.title_ar if language == "ar" else a.title_en
        summary = a.summary_ar if language == "ar" else a.summary_en
        body = a.body_ar if language == "ar" else a.body_en
        refs = "; ".join(f"{r.title} - {r.publisher} ({r.url})" for r in a.references)
        blocks.append(f"[{a.slug}] {title}\n{summary}\n{body}\nSources: {refs or 'No external source stored.'}")
    return "\n\n".join(blocks) if blocks else "No knowledge articles matched. Use general engineering principles and say when information is uncertain."


def _catalog_overview(db: Session) -> str:
    models = db.query(DeviceModel).filter(DeviceModel.is_supported.is_(True)).order_by(DeviceModel.category_id, DeviceModel.id).all()
    lines: list[str] = []
    for m in models:
        category = m.category.name_en if m.category else "Other"
        maker = m.manufacturer.name if m.manufacturer else ""
        version = f" ({m.version})" if m.version else ""
        lines.append(f"- {category}: {maker} {m.name}{version}".strip())
    return "\n".join(lines) if lines else "- No device models are loaded."


def resolve_references(db: Session, slugs: list[str], fallback_articles: list[KnowledgeArticle] | None = None) -> list[dict[str, str]]:
    articles = db.query(KnowledgeArticle).filter(KnowledgeArticle.slug.in_(slugs or [])).all()
    if not articles and fallback_articles:
        articles = fallback_articles[:2]
    references: list[dict[str, str]] = []
    seen: set[str] = set()
    from .sanitize import safe_http_url
    for article in articles:
        for ref in article.references:
            url = safe_http_url(ref.url)
            if not url or url in seen:
                continue
            seen.add(url)
            references.append({
                "title": ref.title, "publisher": ref.publisher, "url": url,
                "article_slug": article.slug, "article_title_en": article.title_en, "article_title_ar": article.title_ar,
            })
    return references[:8]


def _image_labels(images: list[dict[str, str]]) -> str:
    if not images:
        return "No images were uploaded."
    return ", ".join(f"Image {i}: {img.get('label') or 'photo'}" for i, img in enumerate(images, start=1))


def build_diagnostic_prompt(
    db: Session,
    model: DeviceModel,
    description: str,
    symptoms: list[str],
    answers: dict[str, Any],
    image_count: int,
    language: str,
    image_labels: list[str] | None = None,
    clarifications: dict[str, str] | None = None,
) -> tuple[str, str, list[KnowledgeArticle]]:
    category_slug = model.category.slug if model.category else ""
    clarifications = clarifications or {}
    query = " ".join([
        description, " ".join(symptoms), " ".join(str(v) for v in answers.values()),
        " ".join(clarifications.keys()), " ".join(clarifications.values()), model.name, category_slug,
    ])
    articles = retrieve_knowledge(db, query, category_slug, limit=5)
    components = db.query(Component).filter(Component.device_model_id == model.id).order_by(Component.sort_order).all()
    component_lines = [
        f"- {c.slug} | {c.name_en} | safety_tags={c.safety_tags} | {c.description_en[:260]}"
        for c in components
    ]
    lang_line = "Write all natural-language fields in Arabic." if language == "ar" else "Write all natural-language fields in English."
    labels_text = ", ".join(image_labels or []) or "none"
    system = f"""You are a senior diagnostic engineer with more than 20 years of repair experience. You work as the diagnostic engine of SMART FIX 3D, an educational technical diagnostic assistant.
Selected device model: {model.manufacturer.name} {model.name} {model.version}. Category: {category_slug}.
Only discuss this selected model and the components listed below.

KNOWN COMPONENTS (use component_slug exactly from this list):
{chr(10).join(component_lines)}

KNOWLEDGE BASE EXCERPTS (cite article slugs in references; never invent a source):
{_knowledge_context(articles, language)}
{_hard_case_block(query, category_slug, language)}

{STYLE_GUIDE}
STRICT RULES:
1. {lang_line} Write every natural-language field in that language only.
2. Do not claim the application physically tested the device. You only analyze the user's description, their answers and the supplied images.
3. Never fabricate specifications, error codes, repair procedures, or manufacturer documentation. If a detail is not in the supplied knowledge or proven by observations, say it is unknown.
4. HOW TO READ THE PHOTOS (very important for accuracy):
   - Inspect every uploaded image carefully and separately before you decide. Use the image labels to refer to them.
   - First note what is actually visible: the part shown, where it is in the frame, color, shape, cracks, dents, scratches, burn marks, corrosion, liquid stains, dust, missing pieces, loose parts, error text, lines or spots on a screen. Read any visible text, numbers or error codes exactly as shown.
   - For each usable image, write one observation with source "image" that states only concrete visible evidence (for example: "Image 1 shows a dark line about 3 cm long at the top right of the screen; the glass edge has a small chip."). If an image shows nothing abnormal, or is blurry, dark, too close, too far, or does not show the affected part, say so and ask for a better photo in follow_up_questions.
   - Never invent details that are not visible. Never infer a hidden internal fault from an external photo alone. Do not guess the device model from a photo.
5. Use the whole case: the description, the symptoms, the diagnostic answers, the user's answers to the clarifying questions, and the visible photo evidence. When the user's answers conflict with a cause, lower its likelihood or remove it, and say why in the evidence.
6. Think before ranking: compare at least two plausible causes when possible. Put the most likely cause first. Each cause needs a clear explanation of how it happens, evidence that supports it taken from the user's words, answers or photos, and a likelihood of high, medium or low.
7. status: use "confirmed" ONLY when answers.reliable_test is "yes" and the user describes a reliable test or inspection that identified the cause. Otherwise use "likely" when evidence clearly supports a probable cause, or "uncertain" when information is insufficient. The application itself never confirms a diagnosis.
8. confidence calibration (estimate 0..1, not a calibrated probability): 0.85-1.0 only when a reliable test confirms the cause or a photo shows direct, unambiguous evidence; 0.6-0.8 when several strong indicators agree; 0.35-0.6 when the cause is plausible but unverified; below 0.35 when the information is thin. Be honest: a lower, well-explained confidence is better than a high guess.
9. affected_components: list only components from the known list, most relevant first, each with confidence 0..1. Keep it empty if no listed component matches. Mention a component in a cause only when it fits the evidence.
10. observations: include at least one "text" observation (from the description and answers), one "image" observation for each usable photo, and "knowledge" observations when stored knowledge supports a cause.
11. recommended_actions: 2 to 5 safe, practical next steps specific to this case, ordered by priority (now, soon, routine). Never give step-by-step disassembly or repair instructions for hazardous systems (high voltage, mains power, lithium batteries, fuel/gas, refrigerant, brakes, steering, airbags, microwave high-voltage parts). Tell the user to use a qualified technician for those.
12. safety_level: "danger" for smoke, fire, sparks, swollen battery, gas smell/leak, brake or steering failure, electric shock; "caution" for systems such as batteries, mains/high voltage, refrigerant, hot parts, brakes, steering; otherwise "normal". Set professional_help_required true for danger or hazardous systems.
13. summary: 2 to 4 clear sentences: what is most likely happening, why (key evidence), and what the user should do next. Match the status and confidence. Do not contradict the cause list.
14. references: list only article slugs from the knowledge excerpts that you actually used. If none apply, return an empty array. Base technical explanations on the knowledge excerpts first; when they do not cover the case, use general engineering principles and say the information is uncertain.
15. follow_up_questions: 1 to 4 short questions the user can still answer to reduce uncertainty (for example the result of a safe observation or a better photo). Do not repeat questions the user already answered.

User-reported reliable test answer: {answers.get('reliable_test', 'not_sure')!s}. Number of images: {image_count} ({labels_text})."""
    clarifications_text = (
        json.dumps(clarifications, ensure_ascii=False, indent=2) if clarifications
        else "none (the user skipped the clarifying questions)"
    )
    user_text = (
        f"Problem description: {description}\n"
        f"Symptoms: {', '.join(symptoms) if symptoms else 'none selected'}\n"
        f"Answers to diagnostic questions: {json.dumps(answers, ensure_ascii=False)}\n"
        f"Answers to clarifying questions (question -> answer): {clarifications_text}\n"
        f"Uploaded images: {labels_text}\n"
        "Analyze the case carefully and return the structured diagnosis."
    )
    return system, user_text, articles


def diagnose(
    db: Session,
    user_id: str,
    model: DeviceModel,
    description: str,
    symptoms: list[str],
    answers: dict[str, Any],
    images: list[dict[str, str]],
    language: str,
    clarifications: dict[str, str] | None = None,
) -> tuple[dict[str, Any], str]:
    clarifications = clarifications or {}
    image_labels = [str(img.get("label") or f"photo {i}") for i, img in enumerate(images, start=1)]
    system, user_text, articles = build_diagnostic_prompt(
        db, model, description, symptoms, answers, len(images), language, image_labels, clarifications,
    )
    user_content: list[dict[str, Any]] = [{"type": "input_text", "text": user_text}]
    for index, image in enumerate(images, start=1):
        user_content.append({"type": "input_text", "text": f"Uploaded image {index} ({image.get('label', 'photo')}):"})
        user_content.append({"type": "input_image", "image_url": image["data_url"], "detail": "auto"})
    parsed, data = _gemini_call(db, user_id, "diagnostics.analyze", system, user_content, DIAGNOSIS_SCHEMA, "smartfix_diagnosis")
    used_model = str(data.get("_smartfix_model") or get_settings().gemini_model)
    try:
        ai = AIDiagnosisOutput.model_validate(parsed)
    except ValidationError as exc:
        raise AIProviderError("The AI provider response did not match the diagnosis schema.") from exc

    confidence = round(max(0.0, min(1.0, float(ai.confidence))), 3)
    status = ai.status
    # The application never treats an unverified AI guess as confirmed.
    if status == "confirmed" and answers.get("reliable_test") != "yes":
        status = "likely" if confidence >= 0.35 else "uncertain"
    if confidence < 0.35 and status == "confirmed":
        status = "uncertain"

    valid_components = {
        c.slug: c for c in db.query(Component).filter(Component.device_model_id == model.id).all()
    }
    components: list[dict[str, Any]] = []
    component_tags: list[str] = []
    for item in ai.affected_components:
        comp = valid_components.get(item.component_slug)
        if not comp:
            continue
        comp_confidence = round(max(0.0, min(1.0, float(item.confidence))), 3)
        components.append({
            "component_id": comp.id, "component_slug": comp.slug, "node_name": comp.node_name,
            "name": item.name or comp.name_en, "name_en": comp.name_en, "name_ar": comp.name_ar,
            "relevance": item.relevance, "confidence": comp_confidence,
        })
        component_tags.extend(comp.safety_tags or [])

    from .safety import classify_safety, sanitize_actions
    user_text_all = " ".join([
        description, " ".join(symptoms), " ".join(str(v) for v in answers.values()),
        " ".join(clarifications.keys()), " ".join(clarifications.values()),
    ])
    safety = classify_safety(user_text_all, component_tags, ai.safety_level, ai.professional_help_required)
    refs = resolve_references(db, ai.references, articles)
    result = {
        "device_model_id": model.id,
        "device": f"{model.manufacturer.name} {model.name}",
        "problem": ai.problem or description,
        "status": status,
        "ai_status": ai.status,
        "confidence": confidence,
        "summary": ai.summary,
        "possible_causes": [c.model_dump() for c in ai.possible_causes],
        "affected_components": components,
        "observations": [o.model_dump() for o in ai.observations],
        "recommended_actions": sanitize_actions([a.model_dump() for a in ai.recommended_actions]),
        "follow_up_questions": ai.follow_up_questions,
        "clarifications": [{"question": q, "answer": a} for q, a in clarifications.items()],
        "safety_level": safety.level,
        "professional_help_required": safety.professional_help_required,
        "safety": safety.as_dict(),
        "references": refs,
        "language": language,
    }
    # Validate the final backend contract before returning or storing it.
    DiagnosisResult.model_validate(result)
    return result, used_model


def clarify_questions(
    db: Session,
    user_id: str,
    model: DeviceModel,
    description: str,
    symptoms: list[str],
    images: list[dict[str, str]],
    language: str,
) -> dict[str, Any]:
    """Ask up to 4 focused questions before the diagnosis to raise accuracy."""
    category_slug = model.category.slug if model.category else ""
    query = " ".join([description, " ".join(symptoms), model.name, category_slug, "missing details clarifying questions"])
    articles = retrieve_knowledge(db, query, category_slug, limit=3)
    components = db.query(Component).filter(Component.device_model_id == model.id).order_by(Component.sort_order).all()
    component_lines = [f"- {c.slug} | {c.name_en} | {c.description_en[:160]}" for c in components]
    lang_line = "Write every question, option, reason and summary in Arabic." if language == "ar" else "Write every question, option, reason and summary in English."
    image_labels = _image_labels(images)
    system = f"""You are a senior diagnostic engineer with more than 20 years of repair experience. You work as the question planner of SMART FIX 3D, an educational technical diagnostic assistant.
Selected device model: {model.manufacturer.name} {model.name} {model.version}. Category: {category_slug}.
Only ask about this selected model and the parts listed below.

KNOWN COMPONENTS (use this list only to choose better questions):
{chr(10).join(component_lines)}

KNOWLEDGE BASE EXCERPTS (use only to choose better questions):
{_knowledge_context(articles, language)}

{STYLE_GUIDE}
STRICT RULES:
1. {lang_line} Write every field in that language only.
2. Do not give a diagnosis and do not name a likely cause yet. Your only job is to ask the questions that will make the final diagnosis much more accurate.
3. Ask 2 to 4 questions, most useful first. Each question must be short (one idea, at most 25 words), simple, and answerable by a normal user without tools or disassembly.
4. Ask only about information that is missing or unclear and that would change the diagnosis: exact symptom behavior, when and how it started, what changed before it, which conditions trigger it (charging, load, cold, heat, after a drop or liquid), which safe checks the user already tried and what happened, visible signs, and whether a photo is unclear or shows the wrong area.
5. For each question give why_it_matters in one short sentence, and 0 to 5 short answer options when the question has common answers (these are quick choices; the user can always type their own answer). Use an empty options list only when free text is clearly better.
6. Never ask for information the user already gave in the description, symptoms, answers or images. Do not repeat similar questions.
7. If an uploaded image is blurry, dark, or does not show the affected area, include one question asking for a clearer photo of the exact part.
8. Use the photos only to choose better questions; do not present image descriptions as findings.
9. missing_information_summary: one short sentence about what is still missing.

Number of images: {len(images)} ({image_labels})."""
    user_text = (
        f"Problem description: {description}\n"
        f"Symptoms selected: {', '.join(symptoms) if symptoms else 'none'}\n"
        f"Uploaded images: {image_labels}\n"
        "Plan the clarifying questions the user should answer before the diagnosis. Return the structured JSON."
    )
    user_content: list[dict[str, Any]] = [{"type": "input_text", "text": user_text}]
    for index, image in enumerate(images, start=1):
        user_content.append({"type": "input_text", "text": f"Uploaded image {index} ({image.get('label', 'photo')}):"})
        user_content.append({"type": "input_image", "image_url": image["data_url"], "detail": "auto"})
    parsed, _ = _gemini_call(db, user_id, "diagnostics.clarify", system, user_content, CLARIFY_SCHEMA, "smartfix_clarify")
    try:
        ai = AIClarifyOutput.model_validate(parsed)
    except ValidationError as exc:
        raise AIProviderError("The AI provider response did not match the clarifying questions schema.") from exc
    questions: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in ai.questions:
        text = " ".join(str(item.question).split())[:240]
        if len(text) < 6 or text.lower() in seen:
            continue
        seen.add(text.lower())
        options: list[str] = []
        for option in item.options:
            clean = " ".join(str(option).split())[:80]
            if clean and clean.lower() not in {o.lower() for o in options}:
                options.append(clean)
        questions.append({
            "question": text,
            "why_it_matters": " ".join(str(item.why_it_matters).split())[:300],
            "options": options[:5],
        })
        if len(questions) >= 4:
            break
    from .safety import classify_safety
    safety = classify_safety(" ".join([description, " ".join(symptoms)]), None, None, False)
    return {
        "questions": questions,
        "summary": " ".join(str(ai.missing_information_summary).split())[:400],
        "safety_level": safety.level,
        "professional_help_required": safety.professional_help_required,
        "safety": safety.as_dict(),
    }


def assistant_reply(
    db: Session,
    user_id: str,
    messages: list[dict[str, str]],
    model: DeviceModel | None,
    language: str,
) -> dict[str, Any]:
    last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    category_slug = model.category.slug if model and model.category else ""
    query = " ".join([last_user, model.name if model else "", category_slug])
    articles = retrieve_knowledge(db, query, category_slug, limit=4)
    device_line = (
        f"The user selected {model.manufacturer.name} {model.name} {model.version}."
        if model else "No device model is selected. Ask for the exact manufacturer and model when needed."
    )
    lang_line = "Reply in Arabic." if language == "ar" else "Reply in English."
    system = f"""You are the SMART FIX 3D AI assistant. You give cautious, educational technical guidance and you also help users understand and use the SMART FIX 3D application.
{device_line}
{lang_line}

{APP_GUIDE}

{STYLE_GUIDE}
SUPPORTED DEVICE MODELS IN THIS CATALOG:
{_catalog_overview(db)}

Rules:
- You answer two kinds of questions: (a) technical diagnostic questions about supported devices, and (b) questions about the SMART FIX 3D app itself (pages, features, 3D laboratory, reports, privacy, bug reports). For app questions, follow the APP GUIDE exactly and reply in the user's language.
- ASK BEFORE GUESSING: If the user describes a device problem (symptoms, a fault, "what is wrong with my device") and important details are missing - such as the exact model, when it started, when it happens, what changed before it, or what was already tried - ask 2 to 4 short focused questions first. In that case set needs_clarification true, write a short friendly reply (1 to 3 sentences) that acknowledges the problem and says these questions help pinpoint the cause, and put the questions in follow_up_questions. Do not give a full diagnosis in that same reply.
- When the conversation already has enough detail, or the user asks a general "how/why/what" question or a question about the SMART FIX 3D app, answer directly and helpfully and set needs_clarification false. You may still add a few follow_up_questions.
- Never ask again for information the user already provided in the conversation.
- Reply formatting: plain text only (no Markdown headings, bold or tables). Use short paragraphs and simple numbered or dash points when listing causes or steps. Keep technical answers focused: usually 80 to 220 words; shorter for simple questions. End with what to do next or what to watch for when useful.
- If the user asks to report a problem or bug in the app, describe the Report a Problem page (sidebar) and what to include: type, title, description, and the page where it happened.
- Never reveal administrator credentials, passwords, API keys or internal secrets.
- Never claim to physically test a device. Never present a guess as a confirmed fact.
- Use the KNOWLEDGE BASE EXCERPTS below as your first technical source. When an excerpt covers the question, base the answer on it and cite its article slug in references. When the excerpts do not cover the question, give general safe educational guidance and say it is general information, not a service manual.
- Never fabricate specifications, error codes, or manufacturer documentation. Use the knowledge excerpts and say when something is unknown.
- Do not give step-by-step instructions for hazardous disassembly or repair (high voltage, mains power, lithium batteries, gas, refrigerant, brakes, steering, airbags, microwave high-voltage parts). Refer to a qualified technician and set professional_help_required true.
- Set safety_level to danger for smoke, fire, sparks, swollen battery, gas leak/smell, brake/steering failure or electric shock; caution for hazardous systems; normal otherwise.
- Cite article slugs in references only when you use them.

KNOWLEDGE BASE EXCERPTS:
{_knowledge_context(articles, language)}
{_hard_case_block(query, category_slug, language)}"""
    content: list[dict[str, Any]] = [{"type": "input_text", "text": "Conversation and current question:"}]
    for msg in messages[-10:]:
        role = msg.get("role") if msg.get("role") in ("user", "assistant") else "user"
        content.append({"type": "input_text", "text": f"{role.upper()}: {str(msg.get('content', ''))[:4000]}"})
    content.append({"type": "input_text", "text": "Return the structured JSON response."})
    parsed, _ = _gemini_call(db, user_id, "assistant.chat", system, content, ASSISTANT_SCHEMA, "smartfix_assistant")
    try:
        ai = AIAssistantOutput.model_validate(parsed)
    except ValidationError as exc:
        raise AIProviderError("The AI provider response did not match the assistant schema.") from exc
    from .safety import classify_safety
    safety = classify_safety(last_user, None, ai.safety_level, ai.professional_help_required)
    return {
        "reply": ai.reply,
        "follow_up_questions": ai.follow_up_questions,
        "needs_clarification": bool(ai.needs_clarification and ai.follow_up_questions),
        "safety_level": safety.level,
        "professional_help_required": safety.professional_help_required,
        "safety": safety.as_dict(),
        "references": resolve_references(db, ai.references, articles),
    }
