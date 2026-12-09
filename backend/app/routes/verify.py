"""Mathematical verification API route."""

from __future__ import annotations

import sympy as sp
from fastapi import APIRouter, HTTPException

from app.schemas.requests import VerifyRequest
from app.schemas.responses import VerificationInfo
from app.services.verification import (
    verify_derivative,
    verify_equation_solutions,
    verify_integral,
    verify_simplification,
)
from app.utils.parser import safe_parse_equation, safe_parse_expr
from app.utils.validation import MathValidationError, validate_variable_name

router = APIRouter(prefix="/api", tags=["Verification"])


@router.post("/verify", response_model=VerificationInfo)
def verify_endpoint(req: VerifyRequest) -> VerificationInfo:
    try:
        var = sp.Symbol(validate_variable_name(req.variable))
        op = req.operation

        if op == "auto":
            op = "equation" if "=" in req.problem else "numeric"

        if op == "equation":
            parsed_eq = safe_parse_equation(req.problem)
            if not isinstance(parsed_eq, sp.Eq):
                parsed_eq = sp.Eq(parsed_eq, 0)
            ans_clean = req.proposed_answer.strip()
            if "=" in ans_clean:
                ans_clean = ans_clean.split("=", 1)[1].strip()
            candidates = [safe_parse_expr(p.strip()) for p in ans_clean.split(",") if p.strip()]
            verif, _, _ = verify_equation_solutions(parsed_eq, var, candidates)
            return verif

        if op == "derivative":
            orig = safe_parse_expr(req.problem)
            deriv = safe_parse_expr(req.proposed_answer)
            return verify_derivative(orig, deriv, var)

        if op == "integral":
            orig = safe_parse_expr(req.problem)
            ans_text = req.proposed_answer.replace("+ C", "").replace("+ c", "").strip()
            anti = safe_parse_expr(ans_text)
            return verify_integral(orig, anti, var, is_definite=False)

        # Numeric / expression equivalence
        orig = safe_parse_expr(req.problem)
        prop = safe_parse_expr(req.proposed_answer)
        return verify_simplification(orig, prop)

    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Unable to verify the provided expressions.") from exc
