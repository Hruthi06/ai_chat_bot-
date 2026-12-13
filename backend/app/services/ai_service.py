"""Google Gemini AI service module using the official google-genai SDK."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.config import get_settings
from app.prompts.math_prompt import (
    build_chat_system_prompt,
    build_practice_prompt,
    build_reasoning_prompt,
)
from app.schemas.requests import ChatHistoryItem
from app.schemas.responses import (
    ChatResponse,
    ReasoningOptionAnalysis,
    ReasoningResponse,
    SolutionStep,
    VerificationInfo,
)

logger = logging.getLogger("mathgenius.ai")


class AIServiceError(Exception):
    """Base user-safe AI service error."""

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AIConfigMissingError(AIServiceError):
    """Raised when GEMINI_API_KEY is not configured."""

    def __init__(self) -> None:
        super().__init__(
            "AI configuration is incomplete. Please configure the Gemini API key in the backend environment.",
            status_code=503,
        )


def _extract_json_dict(raw_text: str) -> dict[str, Any] | None:
    """Safely parse JSON from model output, stripping optional markdown code fences."""
    if not raw_text:
        return None
    text = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n(.*?)\n```$", text, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        # Try extracting outermost JSON object
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _parse_steps(raw_steps: Any) -> list[SolutionStep]:
    steps: list[SolutionStep] = []
    if not isinstance(raw_steps, list):
        return steps
    for idx, item in enumerate(raw_steps, start=1):
        if isinstance(item, dict):
            steps.append(
                SolutionStep(
                    step_number=int(item.get("step_number") or idx),
                    title=str(item.get("title") or f"Step {idx}"),
                    explanation=str(item.get("explanation") or ""),
                    expression_latex=item.get("expression_latex"),
                )
            )
        elif isinstance(item, str) and item.strip():
            steps.append(
                SolutionStep(
                    step_number=idx,
                    title=f"Step {idx}",
                    explanation=item.strip(),
                )
            )
    return steps


def _handle_api_error(exc: Exception) -> AIServiceError:
    msg = str(exc).lower()
    if isinstance(exc, APIError):
        code = getattr(exc, "code", None)
        if code == 429 or "quota" in msg or "resource_exhausted" in msg or "rate" in msg:
            return AIServiceError(
                "AI usage limit reached. Please try again later or configure another supported provider.",
                status_code=429,
            )
        if code in (401, 403) or "api key" in msg or "permission" in msg or "unauthenticated" in msg:
            return AIServiceError(
                "AI configuration error: please verify your Gemini API key in the backend environment.",
                status_code=401,
            )
        if code == 404 or "not found" in msg or "model" in msg:
            return AIServiceError(
                "The configured AI model is unavailable. Check GEMINI_MODEL in backend environment settings.",
                status_code=502,
            )
    logger.warning("Gemini API call failed (%s): %s", type(exc).__name__, str(exc)[:200])
    return AIServiceError("The AI service is temporarily unavailable. Please try again.", status_code=503)


def _get_client() -> tuple[genai.Client, str]:
    settings = get_settings()
    if not settings.is_ai_configured:
        raise AIConfigMissingError()
    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(
            timeout=15000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    return client, settings.gemini_model


def generate_chat_completion(
    message: str,
    history: list[ChatHistoryItem],
    learning_mode: str,
    domain_mode: str,
    math_context: dict | None = None,
    reasoning_context: dict | None = None,
) -> ChatResponse:
    """Generate a structured chat response via Gemini, enriched with verified backend results."""
    client, model_name = _get_client()
    system_prompt = build_chat_system_prompt(
        learning_mode=learning_mode,
        domain_mode=domain_mode,
        math_context=math_context,
        reasoning_context=reasoning_context,
    )

    contents: list[types.Content] = []
    for item in history[-12:]:
        role = "model" if item.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=item.content)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.3,
                response_mime_type="application/json",
            ),
        )
        raw_text = response.text or ""
    except Exception as exc:
        raise _handle_api_error(exc) from exc

    parsed = _extract_json_dict(raw_text)

    # Determine verification badge honestly from backend engine only
    verif = VerificationInfo(verified=False, status="Verification unavailable")
    if math_context and isinstance(math_context.get("verification"), dict):
        verif = VerificationInfo(**math_context["verification"])
    elif reasoning_context:
        if isinstance(reasoning_context.get("sequence_analysis"), dict):
            verif = VerificationInfo(**reasoning_context["sequence_analysis"]["verification"])
        elif isinstance(reasoning_context.get("truth_table"), dict):
            verif = VerificationInfo(**reasoning_context["truth_table"]["verification"])
        elif isinstance(reasoning_context.get("ordering_puzzle"), dict) and reasoning_context["ordering_puzzle"].get("all_satisfied"):
            verif = VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Constraint satisfaction check",
                details="Verified ordering constraints deterministically.",
            )

    if not parsed:
        if not raw_text.strip():
            raise AIServiceError("The AI service returned an empty response. Please try again.", status_code=502)
        return ChatResponse(
            answer=math_context["answer"] if math_context else "See explanation below",
            explanation=raw_text.strip(),
            steps=_parse_steps(math_context.get("steps") if math_context else []),
            verification=verif,
            topic=math_context.get("topic", "General") if math_context else "General",
            math_computed=math_context,
            reasoning_computed=reasoning_context,
            ai_used=True,
        )

    steps = _parse_steps(parsed.get("steps"))
    if not steps and math_context and math_context.get("steps"):
        steps = _parse_steps(math_context["steps"])

    return ChatResponse(
        answer=str(parsed.get("answer") or (math_context["answer"] if math_context else "")),
        explanation=str(parsed.get("explanation") or ""),
        steps=steps,
        formula=parsed.get("formula"),
        verification=verif,
        topic=str(parsed.get("topic") or (math_context.get("topic") if math_context else "General")),
        category=str(parsed.get("category") or "Mathematics"),
        follow_up_suggestions=[str(s) for s in (parsed.get("follow_up_suggestions") or [])[:4]],
        math_computed=math_context,
        reasoning_computed=reasoning_context,
        ai_used=True,
        learning_tip=parsed.get("learning_tip"),
        practice_prompt=parsed.get("practice_prompt"),
    )


def generate_reasoning_completion(
    question: str,
    category: str,
    options: list[str],
    difficulty: str,
    learning_mode: str,
    deterministic_context: dict | None = None,
) -> ReasoningResponse:
    """Solve and explain a reasoning question using Gemini + deterministic findings."""
    client, model_name = _get_client()
    system_prompt = build_reasoning_prompt(
        category=category,
        options=options,
        difficulty=difficulty,
        learning_mode=learning_mode,
        deterministic_context=deterministic_context,
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=question,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.25,
                response_mime_type="application/json",
            ),
        )
        raw_text = response.text or ""
    except Exception as exc:
        raise _handle_api_error(exc) from exc

    parsed = _extract_json_dict(raw_text)
    verif = VerificationInfo(verified=False, status="Verification unavailable")
    if deterministic_context:
        if isinstance(deterministic_context.get("sequence_analysis"), dict):
            verif = VerificationInfo(**deterministic_context["sequence_analysis"]["verification"])
        elif isinstance(deterministic_context.get("truth_table"), dict):
            verif = VerificationInfo(**deterministic_context["truth_table"]["verification"])
        elif isinstance(deterministic_context.get("ordering_puzzle"), dict) and deterministic_context["ordering_puzzle"].get("all_satisfied"):
            verif = VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Constraint satisfaction check",
                details="Checked every ordering condition against the derived ranking.",
            )

    if not parsed:
        return ReasoningResponse(
            question=question,
            category=category,
            answer="See analysis below",
            explanation=raw_text.strip() or "No response returned.",
            verification=verif,
            ai_used=True,
            deterministic_result=deterministic_context,
        )

    opt_analysis: list[ReasoningOptionAnalysis] = []
    for item in parsed.get("option_analysis") or []:
        if isinstance(item, dict):
            status = str(item.get("status") or "uncertain").lower()
            if status not in ("correct", "incorrect", "uncertain"):
                status = "uncertain"
            opt_analysis.append(
                ReasoningOptionAnalysis(
                    option=str(item.get("option") or ""),
                    status=status,  # type: ignore[arg-type]
                    reason=str(item.get("reason") or ""),
                )
            )

    return ReasoningResponse(
        question=question,
        category=str(parsed.get("category") or category),
        relevant_information=[str(x) for x in (parsed.get("relevant_information") or [])],
        rules_or_conditions=[str(x) for x in (parsed.get("rules_or_conditions") or [])],
        steps=_parse_steps(parsed.get("steps")),
        option_analysis=opt_analysis,
        answer=str(parsed.get("answer") or ""),
        explanation=str(parsed.get("explanation") or ""),
        verification=verif,
        follow_up_suggestions=[str(s) for s in (parsed.get("follow_up_suggestions") or [])[:4]],
        ai_used=True,
        deterministic_result=deterministic_context,
    )


def generate_reasoning_hint(question: str, category: str, options: list[str]) -> str:
    """Generate a concise non-spoilery hint via Gemini."""
    client, model_name = _get_client()
    opt_str = f"\nOptions: {options}" if options else ""
    prompt = (
        f"Provide ONE short, helpful hint (2-3 sentences max) for this {category} problem "
        f"without revealing the final answer:\n\n{question}{opt_str}"
    )
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.4),
        )
        return (response.text or "").strip() or "Break down the problem into individual constraints and test each one step by step."
    except Exception as exc:
        raise _handle_api_error(exc) from exc


def generate_image_analysis(image_bytes: bytes, mime_type: str, prompt_text: str, system_prompt: str) -> dict[str, Any]:
    """Send validated image bytes + prompt to Gemini multimodal model."""
    client, model_name = _get_client()
    try:
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = client.models.generate_content(
            model=model_name,
            contents=[image_part, prompt_text],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )
        raw_text = response.text or ""
    except Exception as exc:
        raise _handle_api_error(exc) from exc

    parsed = _extract_json_dict(raw_text)
    if not parsed:
        raise AIServiceError(
            "Unable to read the mathematical question clearly. Please upload a clearer image or type the question.",
            status_code=422,
        )
    return parsed


def generate_practice_question_ai(topic: str, difficulty: str, question_type: str) -> dict[str, Any]:
    """Generate an original practice problem via Gemini."""
    client, model_name = _get_client()
    system_prompt = build_practice_prompt(topic=topic, difficulty=difficulty, question_type=question_type)
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=f"Generate a {difficulty} {question_type} question for {topic}.",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                response_mime_type="application/json",
            ),
        )
        raw_text = response.text or ""
    except Exception as exc:
        raise _handle_api_error(exc) from exc

    parsed = _extract_json_dict(raw_text)
    if not parsed or not parsed.get("question") or not parsed.get("correct_answer"):
        raise AIServiceError("Failed to generate a valid practice question. Please try again.", status_code=502)
    return parsed
