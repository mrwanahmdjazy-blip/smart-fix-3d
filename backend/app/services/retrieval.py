"""Text normalisation, knowledge scoring and trained hard-case memory.

The local retrieval score is a fixed transparent heuristic plus a small learned
token-to-article weight table (see ``hard_training.py``). The trained table is
stored in ``storage/retrieval_model.json`` and loaded lazily on each request.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..hard_cases import HARD_CASES

MODEL_FILENAME = "retrieval_model.json"
LEARNED_MIN = -0.75
LEARNED_MAX = 2.0

_AR_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u0640]")
AR_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_STOP = {
    "the", "and", "for", "with", "this", "that", "from", "when", "what", "does", "not",
    "في", "من", "علي", "الي", "عن", "هذا", "هذه", "التي", "الذي", "مع", "او", "ان",
    "شنو", "شلون", "ليش",
}


def normalize(text: str) -> str:
    """Fold Arabic spelling variants and diacritics so Arabic queries match stored text."""
    text = _AR_DIACRITICS.sub("", (text or "").lower())
    return text.translate(AR_FOLD)


def tokens(text: str) -> set[str]:
    words = re.findall(r"[\w\u0600-\u06FF]{2,}", normalize(text))
    out: set[str] = set()
    for w in words:
        if w in _STOP or len(w) < 2:
            continue
        out.add(w)
        # Light Arabic stemming: also keep the word without the definite article.
        if len(w) > 4 and w.startswith("ال"):
            out.add(w[2:])
    return out


def _field(article: Any, name: str) -> Any:
    if isinstance(article, dict):
        return article.get(name) or ""
    return getattr(article, name, "") or ""


def base_score(q_tokens: set[str], article: Any, category_slug: str = "") -> float:
    """Transparent first-stage score used before the learned hard-case weights."""
    category = _field(article, "category")
    if category_slug and category == category_slug:
        score = 0.5
    elif category in ("general", "safety", "app"):
        score = 0.15
    else:
        score = 0.0
    slug = _field(article, "slug")
    title_en = _field(article, "title_en")
    title_ar = _field(article, "title_ar")
    tags = " ".join(_field(article, "tags") or [])
    haystack = " ".join([
        slug, title_en, title_ar,
        _field(article, "summary_en"), _field(article, "summary_ar"),
        _field(article, "body_en"), _field(article, "body_ar"), tags,
    ])
    a_tokens = tokens(haystack)
    overlap = len(q_tokens & a_tokens)
    denom = 1 + len(q_tokens) ** 0.5
    score += overlap / denom
    # Terms that appear in the title, slug or tags are stronger signals than a body mention.
    focus = tokens(" ".join([slug, title_en, title_ar, tags]))
    score += 0.6 * len(q_tokens & focus) / denom
    return score


# ---------------------------------------------------------------------------
# Learned model (token -> per-article weights), loaded from storage.
# ---------------------------------------------------------------------------
_model_lock = threading.Lock()
_model_state: dict[str, Any] = {"path": None, "mtime": None, "model": None}


def model_path() -> Path:
    return Path(get_settings().storage_dir) / MODEL_FILENAME


def reset_cache() -> None:
    with _model_lock:
        _model_state.update({"path": None, "mtime": None, "model": None})


def load_model() -> dict[str, Any] | None:
    path = model_path()
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    with _model_lock:
        if _model_state["path"] == str(path) and _model_state["mtime"] == mtime and _model_state["model"]:
            return _model_state["model"]
    try:
        model = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(model, dict) or not isinstance(model.get("slugs"), list) or not isinstance(model.get("tokens"), dict):
        return None
    with _model_lock:
        _model_state.update({"path": str(path), "mtime": mtime, "model": model})
    return model


def learned_scores(q_tokens: set[str]) -> dict[str, float]:
    """Sum the trained token weights for a query and clamp per article."""
    model = load_model()
    if not model or not q_tokens:
        return {}
    slugs: list[str] = model["slugs"]
    table: dict[str, list[float]] = model["tokens"]
    totals = [0.0] * len(slugs)
    hit = False
    for tok in q_tokens:
        row = table.get(tok)
        if not row:
            continue
        hit = True
        for i in range(len(slugs)):
            try:
                totals[i] += float(row[i])
            except (IndexError, TypeError, ValueError):
                continue
    if not hit:
        return {}
    return {
        slug: max(LEARNED_MIN, min(LEARNED_MAX, totals[i]))
        for i, slug in enumerate(slugs)
    }


# ---------------------------------------------------------------------------
# Hard-case memory: matched expert notes added to the AI prompts.
# ---------------------------------------------------------------------------
_CASE_INDEX = [
    (case, tokens(" ".join([
        case["title_en"], case["title_ar"], case["query_en"], case["query_ar"],
    ])))
    for case in HARD_CASES
]


def match_hard_cases(query: str, category_slug: str = "", limit: int = 2) -> list[dict]:
    q = tokens(query)
    if not q:
        return []
    denom = 1 + len(q) ** 0.5
    scored: list[tuple[float, dict]] = []
    for case, case_tokens in _CASE_INDEX:
        overlap = len(q & case_tokens)
        if overlap < 2:
            continue
        score = overlap / denom
        if category_slug and case["category"] == category_slug:
            score += 0.35
        if score >= 0.4:
            scored.append((score, case))
    scored.sort(key=lambda item: (item[0], item[1]["id"]), reverse=True)
    return [case for _, case in scored[:limit]]


def hard_case_notes(query: str, category_slug: str, language: str, limit: int = 2) -> str:
    cases = match_hard_cases(query, category_slug, limit=limit)
    lines: list[str] = []
    for case in cases:
        if language == "ar":
            lines.append(f"- ({case['category']}) {case['title_ar']}: {case['expert_ar']}")
        else:
            lines.append(f"- ({case['category']}) {case['title_en']}: {case['expert_en']}")
    return "\n".join(lines)
