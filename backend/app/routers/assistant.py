from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import DeviceModel, User
from ..schemas import AssistantRequest
from ..services.ai import AIConfigurationError, AIProviderError, assistant_reply
from ..services.rate_limit import enforce_rate_limit
from ..services.audit import record_audit

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat")
def chat(payload: AssistantRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enforce_rate_limit(request, "assistant.chat", 30, 3600, user.id)
    if not payload.messages or payload.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail={"code": "LAST_MESSAGE_MUST_BE_USER", "message": "The last message must come from the user."})
    model = None
    if payload.device_model_id is not None:
        model = db.get(DeviceModel, payload.device_model_id)
        if not model or not model.is_supported:
            raise HTTPException(status_code=404, detail={"code": "MODEL_NOT_FOUND", "message": "This device model is not in the supported catalog."})
    messages = [{"role": m.role, "content": m.content} for m in payload.messages[-12:]]
    try:
        reply = assistant_reply(db, user.id, messages, model, payload.language)
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail={"code": "AI_NOT_CONFIGURED", "message": str(exc)})
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail={"code": "AI_PROVIDER_ERROR", "message": str(exc)})
    record_audit(db, user.id, "assistant.message", "assistant", "", {"device_model_id": payload.device_model_id})
    db.commit()
    return reply
