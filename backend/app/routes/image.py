"""Image-based mathematical and reasoning question upload route."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.responses import ImageQuestionResponse
from app.services.ai_service import AIConfigMissingError, AIServiceError
from app.services.image_service import process_image_question
from app.utils.validation import ImageValidationError

router = APIRouter(prefix="/api", tags=["Image Questions"])


@router.post("/image-question", response_model=ImageQuestionResponse)
async def image_question_endpoint(
    image: UploadFile = File(...),
    note: str = Form(default=""),
    domain_hint: str = Form(default="mixed"),
) -> ImageQuestionResponse:
    try:
        raw_bytes = await image.read()
        return process_image_question(
            raw_bytes=raw_bytes,
            content_type=image.content_type,
            user_note=note,
            domain_hint=domain_hint,
        )
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (AIConfigMissingError, AIServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
