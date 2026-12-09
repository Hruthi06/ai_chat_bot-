"""Logic & Reasoning API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.requests import (
    ReasoningHintRequest,
    ReasoningSolveRequest,
    SequenceRequest,
    TruthTableRequest,
)
from app.schemas.responses import (
    ReasoningResponse,
    SequenceResponse,
    TruthTableResponse,
)
from app.services.ai_service import (
    AIConfigMissingError,
    AIServiceError,
    generate_reasoning_completion,
    generate_reasoning_hint,
)
from app.services.reasoning_engine import (
    analyze_number_sequence,
    analyze_reasoning_deterministic,
    analyze_truth_table,
    build_offline_reasoning_response,
    classify_reasoning_category,
)
from app.utils.validation import MathValidationError

router = APIRouter(prefix="/api/reasoning", tags=["Logic & Reasoning"])


@router.post("/solve", response_model=ReasoningResponse)
def solve_reasoning_endpoint(req: ReasoningSolveRequest) -> ReasoningResponse:
    category = classify_reasoning_category(req.question, req.category)
    det_findings = analyze_reasoning_deterministic(req.question, category)

    try:
        return generate_reasoning_completion(
            question=req.question,
            category=category,
            options=req.options,
            difficulty=req.difficulty,
            learning_mode=req.learning_mode,
            deterministic_context=det_findings,
        )
    except AIConfigMissingError as exc:
        offline = build_offline_reasoning_response(
            question=req.question,
            category=category,
            options=req.options,
            ai_notice=exc.message,
        )
        if offline.verification.verified or offline.deterministic_result:
            return offline
        raise HTTPException(status_code=503, detail=exc.message) from exc
    except AIServiceError as exc:
        offline = build_offline_reasoning_response(
            question=req.question,
            category=category,
            options=req.options,
            ai_notice=exc.message,
        )
        if offline.verification.verified or offline.deterministic_result:
            return offline
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/hint")
def hint_reasoning_endpoint(req: ReasoningHintRequest) -> dict[str, str]:
    category = classify_reasoning_category(req.question, req.category)
    try:
        hint = generate_reasoning_hint(req.question, category, req.options)
        return {"hint": hint, "category": category}
    except AIConfigMissingError as exc:
        # Provide honest deterministic hint if applicable, else surface notice
        det = analyze_reasoning_deterministic(req.question, category)
        if "ordering_puzzle" in det:
            return {
                "hint": "Represent each comparison as a strict inequality (e.g. A > B) and chain them together.",
                "category": category,
            }
        if "sequence_analysis" in det:
            return {
                "hint": "Check the differences or ratios between consecutive terms, or test second-level differences.",
                "category": category,
            }
        raise HTTPException(status_code=503, detail=exc.message) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/truth-table", response_model=TruthTableResponse)
def truth_table_endpoint(req: TruthTableRequest) -> TruthTableResponse:
    try:
        return analyze_truth_table(
            expression=req.expression,
            compare_expression=req.compare_expression,
            premises=req.premises,
            conclusion=req.conclusion,
        )
    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sequence", response_model=SequenceResponse)
def sequence_endpoint(req: SequenceRequest) -> SequenceResponse:
    try:
        return analyze_number_sequence(req.terms)
    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
