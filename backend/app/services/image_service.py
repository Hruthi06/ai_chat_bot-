"""Image-based mathematical & reasoning question processing service."""

from __future__ import annotations

from app.config import get_settings
from app.prompts.math_prompt import build_image_question_prompt
from app.schemas.responses import ImageQuestionResponse, SolutionStep, VerificationInfo
from app.services.ai_service import AIConfigMissingError, AIServiceError, generate_image_analysis
from app.services.math_engine import solve_math
from app.utils.validation import validate_image_upload


def process_image_question(
    raw_bytes: bytes,
    content_type: str | None,
    user_note: str = "",
    domain_hint: str = "mixed",
) -> ImageQuestionResponse:
    """Validate an uploaded question image, extract via Gemini Vision, and verify with SymPy when feasible."""
    settings = get_settings()
    validated_bytes, normalized_mime = validate_image_upload(
        raw_bytes,
        content_type=content_type,
        max_bytes=settings.max_image_bytes,
    )

    if not settings.is_ai_configured:
        raise AIConfigMissingError()

    system_prompt = build_image_question_prompt(domain_hint=domain_hint)
    prompt_text = (
        f"Extract and solve the question in this image. User note: {user_note.strip()}"
        if user_note.strip()
        else "Extract and solve the mathematical or reasoning question shown in this image."
    )

    parsed = generate_image_analysis(
        image_bytes=validated_bytes,
        mime_type=normalized_mime,
        prompt_text=prompt_text,
        system_prompt=system_prompt,
    )

    extracted_q = str(parsed.get("extracted_question") or "").strip()
    if not extracted_q:
        raise AIServiceError(
            "Unable to read the mathematical question clearly. Please upload a clearer image or type the question.",
            status_code=422,
        )

    is_uncertain = bool(parsed.get("is_uncertain", False))
    uncertainty_note = parsed.get("uncertainty_note")
    sympy_candidate = parsed.get("sympy_candidate")

    steps: list[SolutionStep] = []
    for idx, item in enumerate(parsed.get("steps") or [], start=1):
        if isinstance(item, dict):
            steps.append(
                SolutionStep(
                    step_number=int(item.get("step_number") or idx),
                    title=str(item.get("title") or f"Step {idx}"),
                    explanation=str(item.get("explanation") or ""),
                    expression_latex=item.get("expression_latex"),
                )
            )

    answer = str(parsed.get("answer") or "")
    explanation = str(parsed.get("explanation") or "")
    verif = VerificationInfo(verified=False, status="Verification unavailable")

    # Run SymPy verification if an unambiguous symbolic expression was extracted
    if sympy_candidate and isinstance(sympy_candidate, str) and not is_uncertain:
        try:
            sym_res = solve_math(sympy_candidate, operation="auto")
            verif = sym_res.verification
            if sym_res.answer and not answer:
                answer = sym_res.answer
            if not steps and sym_res.steps:
                steps = sym_res.steps
        except Exception:
            pass

    return ImageQuestionResponse(
        extracted_question=extracted_q,
        detected_options=[str(o) for o in (parsed.get("detected_options") or [])],
        category=str(parsed.get("category") or "Mathematics"),
        is_uncertain=is_uncertain,
        uncertainty_note=str(uncertainty_note) if uncertainty_note else None,
        answer=answer,
        explanation=explanation,
        steps=steps,
        formula=parsed.get("formula"),
        verification=verif,
        follow_up_suggestions=[str(s) for s in (parsed.get("follow_up_suggestions") or [])[:4]],
        ai_used=True,
    )
