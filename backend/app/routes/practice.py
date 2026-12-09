"""Practice mode API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.requests import PracticeCheckRequest, PracticeRequest
from app.schemas.responses import PracticeCheckResponse, PracticeQuestionResponse
from app.services.ai_service import AIServiceError
from app.services.practice_service import check_practice_answer, generate_practice_question

router = APIRouter(prefix="/api", tags=["Practice"])


@router.post("/practice", response_model=PracticeQuestionResponse)
def practice_endpoint(req: PracticeRequest) -> PracticeQuestionResponse:
    try:
        return generate_practice_question(
            topic=req.topic,
            difficulty=req.difficulty,
            question_type=req.question_type,
        )
    except AIServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/practice/check", response_model=PracticeCheckResponse)
def practice_check_endpoint(req: PracticeCheckRequest) -> PracticeCheckResponse:
    return check_practice_answer(
        question=req.question,
        correct_answer=req.correct_answer,
        user_answer=req.user_answer,
        topic=req.topic,
        question_type=req.question_type,
    )
