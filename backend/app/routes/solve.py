"""Mathematical computation, calculator, and explanation routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.requests import CalculateRequest, ExplainRequest, SolveRequest
from app.schemas.responses import CalculateResponse, ChatResponse, SolveResponse
from app.services.ai_service import (
    AIConfigMissingError,
    AIServiceError,
    generate_chat_completion,
)
from app.services.math_engine import calculate_expression, solve_math, try_auto_math_from_natural_language
from app.utils.validation import MathTimeoutError, MathValidationError

router = APIRouter(prefix="/api", tags=["Math Solver & Calculator"])


@router.post("/solve", response_model=SolveResponse)
def solve_endpoint(req: SolveRequest) -> SolveResponse:
    try:
        return solve_math(
            expression=req.expression,
            operation=req.operation,
            variable=req.variable,
            lower_limit=req.lower_limit,
            upper_limit=req.upper_limit,
            point=req.point,
            order=req.order,
            secondary_expression=req.secondary_expression,
        )
    except MathTimeoutError as exc:
        raise HTTPException(status_code=408, detail=str(exc)) from exc
    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Unable to interpret this mathematical expression. Please check your equation.",
        ) from exc


@router.post("/calculate", response_model=CalculateResponse)
def calculate_endpoint(req: CalculateRequest) -> CalculateResponse:
    try:
        return calculate_expression(req.expression)
    except MathTimeoutError as exc:
        raise HTTPException(status_code=408, detail=str(exc)) from exc
    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Unable to interpret this mathematical expression. Please check your input.",
        ) from exc


@router.post("/explain", response_model=ChatResponse)
def explain_endpoint(req: ExplainRequest) -> ChatResponse:
    math_res = try_auto_math_from_natural_language(req.topic_or_expression)
    math_ctx = math_res.model_dump() if math_res else None
    try:
        return generate_chat_completion(
            message=f"Explain clearly: {req.topic_or_expression}",
            history=[],
            learning_mode=req.learning_mode,
            domain_mode=req.domain_mode,
            math_context=math_ctx,
        )
    except (AIConfigMissingError, AIServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
