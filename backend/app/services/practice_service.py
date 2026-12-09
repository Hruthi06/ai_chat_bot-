"""Practice question generation & answer-checking service."""

from __future__ import annotations

import random
import re

import sympy as sp

from app.config import get_settings
from app.schemas.responses import (
    PracticeCheckResponse,
    PracticeQuestionResponse,
    SolutionStep,
    VerificationInfo,
)
from app.services.ai_service import (
    AIConfigMissingError,
    AIServiceError,
    generate_practice_question_ai,
)
from app.services.math_engine import solve_math
from app.services.reasoning_engine import analyze_number_sequence
from app.utils.parser import safe_parse_expr


def _generate_sympy_algorithmic_question(
    topic: str, difficulty: str, question_type: str, ai_notice: str
) -> PracticeQuestionResponse:
    """Dynamically synthesize a verifiable practice question using SymPy/Python when AI is unconfigured."""
    lower = topic.lower()
    x = sp.Symbol("x")

    # Numerical Reasoning / Sequence
    if "numerical" in lower or question_type == "sequence":
        if difficulty == "beginner":
            start = random.randint(2, 12)
            step = random.randint(3, 9)
            terms = [start + i * step for i in range(5)]
            nxt = start + 5 * step
            rule = f"Add {step} to each consecutive term."
        elif difficulty == "intermediate":
            start = random.randint(1, 5)
            d2 = random.randint(2, 4)
            terms = [start]
            d = random.randint(2, 5)
            for _ in range(4):
                terms.append(terms[-1] + d)
                d += d2
            nxt = terms[-1] + d
            rule = f"First differences increase by {d2} at each step."
        else:
            a = random.randint(2, 4)
            b = random.randint(1, 5)
            terms = [a]
            for _ in range(4):
                terms.append(2 * terms[-1] + b)
            nxt = 2 * terms[-1] + b
            rule = f"Each term follows a_n = 2·a_{{n-1}} + {b}."

        seq_check = analyze_number_sequence(", ".join(str(t) for t in terms))
        distractors = [nxt + d for d in (-3, 2, 5) if nxt + d != nxt][:3]
        options = [str(v) for v in [nxt] + distractors]
        random.shuffle(options)
        return PracticeQuestionResponse(
            question=f"Find the next number in the sequence: {', '.join(str(t) for t in terms)}, ?",
            topic=topic,
            difficulty=difficulty,
            question_type=question_type,
            options=options if question_type == "multiple_choice" else [],
            hint="Look closely at the differences or ratio between consecutive terms.",
            correct_answer=str(nxt),
            explanation=rule,
            steps=[
                SolutionStep(
                    step_number=1,
                    title="Inspect consecutive differences",
                    explanation=rule,
                ),
                SolutionStep(
                    step_number=2,
                    title="Compute next term",
                    explanation=f"Applying the rule gives {nxt}.",
                ),
            ],
            verification=seq_check.verification,
            source="sympy_engine",
            ai_notice=ai_notice,
        )

    # Calculus or Algebra or Arithmetic parameterized generation
    if "calculus" in lower:
        a = random.randint(2, 6)
        b = random.randint(1, 8)
        n = 2 if difficulty == "beginner" else random.randint(3, 5)
        expr = a * x**n + b * x
        if random.choice([True, False]):
            res = solve_math(str(expr), operation="differentiate")
            q_text = f"Find the derivative of $f(x) = {sp.latex(expr)}$ with respect to $x$."
            ans = res.answer
            hint = "Apply the power rule $\\frac{d}{dx}(x^n) = n x^{n-1}$ term by term."
        else:
            res = solve_math(str(expr), operation="integrate")
            q_text = f"Find the indefinite integral $\\int ({sp.latex(expr)})\\,dx$."
            ans = res.answer
            hint = "Apply the reverse power rule $\\int x^n\\,dx = \\frac{x^{n+1}}{n+1} + C$."

        options = []
        if question_type == "multiple_choice":
            wrong1 = str(sp.simplify(safe_parse_expr(ans.replace("+ C", "")) + x))
            wrong2 = str(sp.simplify(safe_parse_expr(ans.replace("+ C", "")) * 2))
            wrong3 = str(sp.simplify(safe_parse_expr(ans.replace("+ C", "")) - b))
            if "+ C" in ans:
                options = [ans, f"{wrong1} + C", f"{wrong2} + C", f"{wrong3} + C"]
            else:
                options = [ans, wrong1, wrong2, wrong3]
            options = list(dict.fromkeys(options))[:4]
            random.shuffle(options)

        return PracticeQuestionResponse(
            question=q_text,
            topic=topic,
            difficulty=difficulty,
            question_type=question_type,
            options=options,
            hint=hint,
            correct_answer=ans,
            explanation=f"Computed and verified symbolically: {ans}",
            steps=res.steps,
            verification=res.verification,
            source="sympy_engine",
            ai_notice=ai_notice,
        )

    # Quantitative Aptitude / Percentages
    if "aptitude" in lower or "arithmetic" in lower:
        pct = random.choice([10, 15, 20, 25, 30, 40])
        base = random.choice([120, 200, 250, 400, 500, 800])
        eq_str = f"{pct}% of {base}"
        res = solve_math(eq_str, operation="evaluate")
        val = int(float(res.numeric_approximation or res.answer))
        options = []
        if question_type == "multiple_choice":
            options = [str(val), str(val + 10), str(max(1, val - 15)), str(val + 25)]
            random.shuffle(options)
        return PracticeQuestionResponse(
            question=f"Calculate ${pct}\\%$ of ${base}$.",
            topic=topic,
            difficulty=difficulty,
            question_type=question_type,
            options=options,
            hint=f"Convert ${pct}\\%$ to $\\frac{{{pct}}}{{100}}$ and multiply by ${base}$.",
            correct_answer=str(val),
            explanation=f"${pct}\\%$ of ${base} = \\frac{{{pct}}}{{100}} \\times {base} = {val}$.",
            steps=res.steps,
            verification=res.verification,
            source="sympy_engine",
            ai_notice=ai_notice,
        )

    # Default Algebra linear/quadratic equation
    if difficulty == "beginner":
        a = random.randint(2, 7)
        sol = random.randint(2, 12)
        b = random.randint(1, 15)
        rhs = a * sol + b
        eq_str = f"{a}*x + {b} = {rhs}"
    else:
        r1 = random.randint(1, 6)
        r2 = random.randint(-5, -1) if difficulty == "advanced" else random.randint(2, 7)
        poly = sp.expand((x - r1) * (x - r2))
        eq_str = f"{poly} = 0"

    res = solve_math(eq_str, operation="solve")
    pretty_eq = eq_str.replace("*", "")
    options = []
    if question_type == "multiple_choice":
        if difficulty == "beginner":
            sol_num = int(res.numeric_approximation or "0")
            options = [f"x = {sol_num}", f"x = {sol_num + 2}", f"x = {sol_num - 1}", f"x = {sol_num + 4}"]
        else:
            options = [res.answer, "x = 0, x = 1", "x = -1, x = -2", "x = 3, x = 4"]
        options = list(dict.fromkeys(options))[:4]
        random.shuffle(options)
    elif question_type == "true_false":
        options = ["True", "False"]

    return PracticeQuestionResponse(
        question=f"Solve the equation: ${pretty_eq}$",
        topic=topic,
        difficulty=difficulty,
        question_type=question_type,
        options=options,
        hint="Isolate the variable or factor the polynomial into linear terms.",
        correct_answer=res.answer,
        explanation=f"Solved using SymPy and verified by substitution: {res.answer}",
        steps=res.steps,
        verification=res.verification,
        source="sympy_engine",
        ai_notice=ai_notice,
    )


def generate_practice_question(topic: str, difficulty: str, question_type: str) -> PracticeQuestionResponse:
    """Generate a practice question using Gemini when configured, with SymPy verification."""
    settings = get_settings()
    if not settings.is_ai_configured:
        notice = (
            "AI configuration is incomplete. Configure GEMINI_API_KEY in backend/.env for AI-authored "
            "questions across all reasoning topics. Showing a SymPy-computed practice problem instead."
        )
        return _generate_sympy_algorithmic_question(topic, difficulty, question_type, notice)

    try:
        parsed = generate_practice_question_ai(topic, difficulty, question_type)
    except (AIConfigMissingError, AIServiceError) as exc:
        return _generate_sympy_algorithmic_question(topic, difficulty, question_type, exc.message)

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

    verif = VerificationInfo(verified=False, status="Verification unavailable")
    sympy_prob = parsed.get("sympy_problem")
    sympy_op = parsed.get("sympy_operation") or "auto"
    correct_ans = str(parsed["correct_answer"])

    if isinstance(sympy_prob, str) and sympy_prob.strip():
        try:
            sym_res = solve_math(sympy_prob.strip(), operation=sympy_op)
            if sym_res.verification.verified:
                verif = sym_res.verification
                if not steps:
                    steps = sym_res.steps
        except Exception:
            pass

    return PracticeQuestionResponse(
        question=str(parsed["question"]),
        topic=topic,
        difficulty=difficulty,
        question_type=question_type,
        options=[str(o) for o in (parsed.get("options") or [])],
        hint=parsed.get("hint"),
        correct_answer=correct_ans,
        explanation=str(parsed.get("explanation") or ""),
        steps=steps,
        verification=verif,
        source="ai",
    )


def _strip_var_prefix(s: str) -> str:
    cleaned = s.strip()
    cleaned = re.sub(r"^[a-zA-Z]\s*=\s*", "", cleaned)
    cleaned = re.sub(r"\s*\+\s*C$", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def check_practice_answer(
    question: str,
    correct_answer: str,
    user_answer: str,
    topic: str = "Mathematics",
    question_type: str = "short_answer",
) -> PracticeCheckResponse:
    """Check a user's practice answer using symbolic equivalence when possible, or exact text match."""
    u = user_answer.strip()
    c = correct_answer.strip()

    if u.lower() == c.lower():
        return PracticeCheckResponse(
            is_correct=True,
            verdict="Correct",
            feedback="Exact match with the expected answer.",
            correct_answer=correct_answer,
            verification=VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Exact string match",
                details="Your answer matches the expected answer.",
            ),
        )

    # Try symbolic comparison via SymPy
    try:
        u_clean = _strip_var_prefix(u)
        c_clean = _strip_var_prefix(c)
        u_expr = safe_parse_expr(u_clean)
        c_expr = safe_parse_expr(c_clean)
        if sp.simplify(u_expr - c_expr) == 0:
            return PracticeCheckResponse(
                is_correct=True,
                verdict="Correct",
                feedback="Your answer is mathematically equivalent to the expected solution.",
                correct_answer=correct_answer,
                verification=VerificationInfo(
                    verified=True,
                    status="Symbolically verified",
                    method="SymPy equivalence check",
                    details="Confirmed symbolic difference equals zero.",
                ),
            )
    except Exception:
        pass

    return PracticeCheckResponse(
        is_correct=False,
        verdict="Incorrect",
        feedback=f"Your answer '{user_answer}' did not match '{correct_answer}'. Review the explanation to see each step.",
        correct_answer=correct_answer,
        verification=VerificationInfo(
            verified=False,
            status="Verification unavailable",
            method="Answer comparison",
            details="Did not match expected answer.",
        ),
    )
