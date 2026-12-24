from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------- Auth & account ----------
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    language: Literal["en", "ar"] = "en"
    country: str = Field(default="", max_length=80)
    accept_terms: bool

    @field_validator("accept_terms")
    @classmethod
    def must_accept(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must accept the terms of use and the privacy policy.")
        return v

    @field_validator("password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class LoginRequest(BaseModel):
    # Plain string so the administrator account can sign in with the short login "admin".
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=80)


class SettingsUpdate(BaseModel):
    language: Literal["en", "ar"] | None = None
    notifications_enabled: bool | None = None


class DeleteAccountRequest(BaseModel):
    password: str
    confirmation: str


# ---------- Device catalog ----------
class ComponentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    node_name: str
    name_en: str
    name_ar: str
    description_en: str
    description_ar: str
    specs: dict[str, Any] = {}
    safety_tags: list[str] = []
    related_slugs: list[str] = []


class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    asset_uid: str
    name: str
    file_url: str
    preview_url: str
    version: str
    license: str
    is_representative: bool
    asset_metadata: dict[str, Any] = {}
    animations: list[Any] = []


class ModelOut(BaseModel):
    id: int
    name: str
    slug: str
    version: str
    release_year: int | None
    is_supported: bool
    manufacturer_id: int
    manufacturer_name: str
    category_id: int
    category_slug: str
    notes_en: str
    notes_ar: str
    asset: AssetOut | None = None
    components: list[ComponentOut] = []


class CategoryOut(BaseModel):
    id: int
    slug: str
    name_en: str
    name_ar: str
    description_en: str
    description_ar: str
    icon: str
    models: list[ModelOut] = []


# ---------- AI structured output ----------
class AICause(BaseModel):
    title: str
    explanation: str
    likelihood: Literal["high", "medium", "low"]
    evidence: list[str]


class AIComponentRef(BaseModel):
    component_slug: str
    name: str
    relevance: str
    confidence: float


class AIObservation(BaseModel):
    source: Literal["text", "image", "knowledge"]
    detail: str


class AIAction(BaseModel):
    action: str
    priority: Literal["now", "soon", "routine"]
    safety_note: str | None = None


class AIDiagnosisOutput(BaseModel):
    problem: str
    status: Literal["confirmed", "likely", "uncertain"]
    confidence: float
    summary: str
    possible_causes: list[AICause]
    affected_components: list[AIComponentRef]
    observations: list[AIObservation]
    recommended_actions: list[AIAction]
    follow_up_questions: list[str]
    safety_level: Literal["normal", "caution", "danger"]
    professional_help_required: bool
    references: list[str]


class ClarifyQuestion(BaseModel):
    question: str
    why_it_matters: str = ""
    options: list[str] = []


class AIClarifyOutput(BaseModel):
    questions: list[ClarifyQuestion]
    missing_information_summary: str = ""


class AIAssistantOutput(BaseModel):
    reply: str
    follow_up_questions: list[str]
    safety_level: Literal["normal", "caution", "danger"]
    professional_help_required: bool
    references: list[str]
    needs_clarification: bool = False


class DiagnosisResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    device_model_id: int
    device: str
    problem: str
    status: Literal["confirmed", "likely", "uncertain"]
    ai_status: str = "likely"
    confidence: float
    summary: str
    possible_causes: list[dict[str, Any]]
    affected_components: list[dict[str, Any]]
    observations: list[dict[str, Any]]
    recommended_actions: list[dict[str, Any]]
    follow_up_questions: list[str] = []
    clarifications: list[dict[str, str]] = []
    safety_level: Literal["normal", "caution", "danger"]
    professional_help_required: bool
    safety: dict[str, Any] = {}
    references: list[dict[str, Any]] = []
    language: str = "en"


class AssistantMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class AssistantRequest(BaseModel):
    messages: list[AssistantMessage] = Field(min_length=1, max_length=20)
    device_model_id: int | None = None
    language: Literal["en", "ar"] = "en"


class ShareScreenshot(BaseModel):
    image_data: str = Field(max_length=8_000_000)
    caption: str = Field(default="", max_length=160)


# ---------- Bug reports / feedback ----------
class BugReportCreate(BaseModel):
    kind: Literal["bug", "suggestion", "other"] = "bug"
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=4000)
    page: str = Field(default="", max_length=200)

    @field_validator("title", "description")
    @classmethod
    def not_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("This field is too short.")
        return cleaned


class BugReportAdminUpdate(BaseModel):
    status: Literal["open", "in_review", "resolved", "closed"]
    admin_note: str = Field(default="", max_length=2000)
