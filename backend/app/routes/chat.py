"""Chat API route integrating SymPy, Reasoning Engine, and Gemini AI."""

from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException

from app.schemas.requests import ChatRequest
from app.schemas.responses import ChatResponse, VerificationInfo
from app.services.ai_service import (
    AIConfigMissingError,
    AIServiceError,
    generate_chat_completion,
)
from app.services.auth_service import AuthError, decode_access_token
from app.services.conversation_helper import try_basic_conversation_reply
from app.services.kb_reasoning_engine import (
    build_kb_chat_response,
    reason_with_knowledge_base,
)
from app.services.math_engine import try_auto_math_from_natural_language
from app.services.reasoning_engine import (
    analyze_reasoning_deterministic,
    build_offline_reasoning_response,
)

router = APIRouter(prefix="/api", tags=["Chat"])


def _optional_user_name(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        payload = decode_access_token(authorization.split(" ", 1)[1].strip())
        return payload.get("name")
    except AuthError:
        return None


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(
    req: ChatRequest,
    authorization: str | None = Header(default=None),
) -> ChatResponse:
    user_name = _optional_user_name(authorization)
    math_res = None
    reasoning_res = None
    kb_res = reason_with_knowledge_base(req.message, req.history)

    if req.domain_mode in ("mathematics", "mixed"):
        math_res = try_auto_math_from_natural_language(req.message)

    if req.domain_mode in ("logic_reasoning", "mixed"):
        det = analyze_reasoning_deterministic(req.message)
        if any(k in det for k in ("ordering_puzzle", "sequence_analysis", "truth_table")):
            reasoning_res = det

    if kb_res is not None:
        reasoning_res = {**(reasoning_res or {}), "kb_inference": kb_res}

    math_ctx = math_res.model_dump() if math_res else None

    try:
        return generate_chat_completion(
            message=req.message,
            history=req.history,
            learning_mode=req.learning_mode,
            domain_mode=req.domain_mode,
            math_context=math_ctx,
            reasoning_context=reasoning_res,
        )
    except AIConfigMissingError as exc:
        # Handle basic greetings/conversation naturally even without API key
        convo_reply = try_basic_conversation_reply(req.message, user_name=user_name)
        if convo_reply is not None:
            return convo_reply
        # If deterministic SymPy solved a math query, prioritize it
        if math_res is not None:
            return ChatResponse(
                answer=f"${math_res.latex}$" if math_res.latex else math_res.answer,
                explanation=(
                    f"Computed directly via the SymPy mathematical engine. "
                    f"({exc.message})"
                ),
                steps=math_res.steps,
                verification=math_res.verification,
                topic=math_res.topic,
                category="Mathematics",
                math_computed=math_ctx,
                ai_used=False,
                ai_notice=exc.message,
                follow_up_suggestions=[
                    "Verify another equation",
                    "Explain this step by step",
                ],
            )
        # Handle Knowledge Base & IF-THEN rule inference deterministically
        if kb_res is not None:
            return build_kb_chat_response(req.message, kb_res)
        if reasoning_res is not None:
            offline = build_offline_reasoning_response(
                question=req.message,
                category="auto",
                options=[],
                ai_notice=exc.message,
            )
            return ChatResponse(
                answer=offline.answer,
                explanation=offline.explanation,
                steps=offline.steps,
                verification=offline.verification,
                topic=offline.category,
                category=offline.category,
                reasoning_computed=reasoning_res,
                ai_used=False,
                ai_notice=exc.message,
            )
        return ChatResponse(
            answer="I don't have enough facts or rules in my Knowledge Base to answer that yet.",
            explanation=(
                "Running in **Rule-Based & SymPy Mode** (no external AI API key required). "
                "You can teach me rules like `IF <condition> THEN <conclusion>`, "
                "ask math questions (e.g. `Solve 2x + 5 = 15`), ordering puzzles, or Knowledge Base concepts."
            ),
            topic="Knowledge Base",
            category="Reasoning & Logic",
            verification=VerificationInfo(verified=False, status="Verification unavailable"),
            ai_used=False,
            follow_up_suggestions=[
                "IF it rains THEN the ground gets wet. It rains.",
                "What is Forward Chaining?",
                "Solve 2x + 5 = 15",
            ],
        )
    except AIServiceError as exc:
        convo_reply = try_basic_conversation_reply(req.message, user_name=user_name)
        if convo_reply is not None:
            return convo_reply
        # On transient AI failure, prioritize math result if available, else KB/reasoning inference
        if math_res is not None:
            return ChatResponse(
                answer=f"${math_res.latex}$" if math_res.latex else math_res.answer,
                explanation=f"Computed via SymPy engine. ({exc.message})",
                steps=math_res.steps,
                verification=math_res.verification,
                topic=math_res.topic,
                category="Mathematics",
                math_computed=math_ctx,
                ai_used=False,
                ai_notice=exc.message,
            )
        if kb_res is not None:
            return build_kb_chat_response(req.message, kb_res)
        if reasoning_res is not None:
            offline = build_offline_reasoning_response(
                question=req.message,
                category="auto",
                options=[],
                ai_notice=exc.message,
            )
            return ChatResponse(
                answer=offline.answer,
                explanation=offline.explanation,
                steps=offline.steps,
                verification=offline.verification,
                topic=offline.category,
                category=offline.category,
                reasoning_computed=reasoning_res,
                ai_used=False,
                ai_notice=exc.message,
            )
        return ChatResponse(
            answer="I don't have enough facts or rules in my Knowledge Base to answer that yet.",
            explanation=(
                "You can teach me rules like `IF <condition> THEN <conclusion>`, "
                "ask math questions (e.g. `Solve 2x + 5 = 15`), ordering puzzles, or Knowledge Base concepts."
            ),
            topic="Knowledge Base",
            category="Reasoning & Logic",
            verification=VerificationInfo(verified=False, status="Verification unavailable"),
            ai_used=False,
            ai_notice=exc.message,
            follow_up_suggestions=[
                "IF it rains THEN the ground gets wet. It rains.",
                "What is Forward Chaining?",
                "Solve 2x + 5 = 15",
            ],
        )
