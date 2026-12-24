from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

LEVELS = {"normal": 0, "caution": 1, "danger": 2}

DANGER_TERMS = [
    "smoke", "burning smell", "burning", "sparks", "sparking", "fire", "swollen battery", "swollen", "punctured battery",
    "brake failure", "brakes failed", "no brakes", "steering failed", "lost steering", "gas leak", "gas smell", "smell gas",
    "carbon monoxide", "refrigerant leak", "ammonia smell", "electric shock", "shocked me", "overheating while charging", "melted",
    "دخان", "رائحة حريق", "حريق", "شرر", "بطارية منتفخة", "انتفاخ البطارية", "فشل الفرامل", "الفرامل لا تعمل", "فشل التوجيه",
    "تسرب غاز", "رائحة غاز", "تسرب غاز التبريد", "صعقة كهربائية", "ذوبان", "احتراق",
]
CAUTION_TERMS = [
    "battery", "charging", "charger", "power supply", "motherboard", "capacitor", "high voltage", "inverter", "compressor",
    "refrigerant", "gas", "hot", "overheat", "coolant", "brake", "brakes", "steering", "suspension", "airbag", "microwave",
    "magnetron", "alternator", "engine", "بطارية", "شحن", "الشاحن", "مصدر الطاقة", "اللوحة الأم", "مكثف", "جهد عالٍ",
    "عاكس", "ضاغط", "غاز التبريد", "ساخن", "سخونة", "مبرد", "فرامل", "توجيه", "نظام التعليق", "وسادة هوائية", "مايكروويف", "مغناطيسترون", "محرك",
]

TAG_LEVEL = {
    "high_voltage": "caution",
    "lithium_battery": "caution",
    "brakes": "caution",
    "steering": "caution",
    "gas": "caution",
    "refrigerant": "caution",
    "high_temperature": "caution",
    "dangerous_mechanics": "caution",
    "microwave_high_voltage": "caution",
}

HAZARDOUS_ACTION = re.compile(
    r"(open|disassemble|remove|bypass|short|puncture|cut|discharge|touch|replace|repair)\b.{0,60}\b("
    r"high[- ]voltage|power supply|inverter|capacitor|microwave|magnetron|compressor|refrigerant|brake line|brake system|"
    r"steering|airbag|swollen battery|lithium battery|gas valve|gas line|electrical panel)",
    re.IGNORECASE,
)
HAZARDOUS_ACTION_AR = re.compile(
    r"(افتح|فك|أزل|تجاوز|اقصر|اثقب|اقطع|فرغ|المس|استبدل|أصلح).{0,60}(جهد عالٍ|مصدر الطاقة|العاكس|المكثف|المايكروويف|المغناطيسترون|الضاغط|غاز التبريد|خط الفرامل|نظام الفرامل|التوجيه|الوسادة الهوائية|البطارية المنتفخة|بطارية الليثيوم|صمام الغاز|خط الغاز)"
)


@dataclass
class SafetyAssessment:
    level: str = "normal"
    reasons: list[str] = field(default_factory=list)
    reasons_ar: list[str] = field(default_factory=list)
    professional_help_required: bool = False
    notices: list[dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "reasons": self.reasons,
            "reasons_ar": self.reasons_ar,
            "professional_help_required": self.professional_help_required,
            "notices": self.notices,
        }


def _max_level(a: str, b: str) -> str:
    return a if LEVELS.get(a, 0) >= LEVELS.get(b, 0) else b


def _notices(level: str) -> list[dict[str, str]]:
    base = {
        "normal": [
            {"en": "This is an educational assessment, not a physical test or a replacement for a qualified technician.", "ar": "هذا تقييم تعليمي، وليس فحصاً فعلياً ولا بديلاً عن فني مؤهل."},
        ],
        "caution": [
            {"en": "This system can be hazardous. Do not open or repair it yourself. Let a qualified technician inspect it.", "ar": "قد يشكل هذا النظام خطراً. لا تفتحه أو تصلحه بنفسك. اطلب فحصه من فني مؤهل."},
            {"en": "This is an educational assessment, not a physical test or a replacement for a qualified technician.", "ar": "هذا تقييم تعليمي، وليس فحصاً فعلياً ولا بديلاً عن فني مؤهل."},
        ],
        "danger": [
            {"en": "Danger: stop using the device. Keep people away. Do not open, touch or repair it yourself. Contact a qualified technician or emergency service.", "ar": "خطر: توقف عن استخدام الجهاز. أبعد الأشخاص. لا تفتحه أو تلمسه أو تصلحه بنفسك. تواصل مع فني مؤهل أو خدمة طوارئ."},
            {"en": "This is an educational assessment, not a physical test or a replacement for a qualified technician.", "ar": "هذا تقييم تعليمي، وليس فحصاً فعلياً ولا بديلاً عن فني مؤهل."},
        ],
    }
    return base.get(level, base["normal"])


def classify_safety(
    text: str,
    component_tags: list[str] | None = None,
    ai_level: str | None = None,
    ai_professional_help: bool = False,
) -> SafetyAssessment:
    level = ai_level if ai_level in LEVELS else "normal"
    reasons: list[str] = []
    reasons_ar: list[str] = []
    lowered = (text or "").lower()

    for term in DANGER_TERMS:
        if term in lowered:
            level = _max_level(level, "danger")
            reasons.append(f"The description mentions a potentially dangerous sign: '{term}'.")
            reasons_ar.append(f"يذكر الوصف علامة خطر محتملة: «{term}».")
    for term in CAUTION_TERMS:
        if term in lowered:
            level = _max_level(level, "caution")
            reasons.append(f"The device involves a system that needs care: '{term}'.")
            reasons_ar.append(f"يتضمن الجهاز نظاماً يحتاج إلى حذر: «{term}».")
    for tag in component_tags or []:
        mapped = TAG_LEVEL.get(tag)
        if mapped:
            level = _max_level(level, mapped)
            reasons.append(f"An affected component is tagged '{tag}'.")
            reasons_ar.append(f"أحد المكونات المتأثرة يحمل التصنيف «{tag}».")

    if ai_level == "danger":
        reasons.append("The AI assessment flagged a dangerous condition.")
        reasons_ar.append("أشار تقييم الذكاء الاصطناعي إلى حالة خطرة.")

    professional = bool(ai_professional_help or level == "danger")
    if level == "caution" and component_tags:
        professional = professional or any(TAG_LEVEL.get(t) for t in component_tags)
    return SafetyAssessment(
        level=level,
        reasons=list(dict.fromkeys(reasons))[:8],
        reasons_ar=list(dict.fromkeys(reasons_ar))[:8],
        professional_help_required=professional,
        notices=_notices(level),
    )


def sanitize_actions(actions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Replace any hazardous do-it-yourself instruction with a safe referral."""
    sanitized: list[dict[str, Any]] = []
    for item in actions:
        action = str(item.get("action", "")).strip()
        if not action:
            continue
        if HAZARDOUS_ACTION.search(action) or HAZARDOUS_ACTION_AR.search(action):
            item = {
                **item,
                "action": "Do not open or repair this hazardous system yourself. Arrange an inspection by a qualified technician.",
                "priority": "now",
                "safety_note": "Hazardous system - professional inspection required.",
            }
        else:
            item = {**item, "action": action}
        sanitized.append(item)
    if not sanitized:
        sanitized.append({
            "action": "Book an inspection with a qualified technician to verify the cause.",
            "priority": "soon",
            "safety_note": None,
        })
    return sanitized
