"""Safe mathematical expression, equation, and matrix parser built on SymPy."""

from __future__ import annotations

import re
from typing import Any

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.utils.validation import MathValidationError, validate_math_text

SAFE_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

# Restricted global dictionary with no Python builtins, only SymPy numeric/expression primitives.
SAFE_GLOBALS: dict[str, Any] = {
    "__builtins__": {},
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Symbol": sp.Symbol,
    "Mul": sp.Mul,
    "Add": sp.Add,
    "Pow": sp.Pow,
    "Tuple": sp.Tuple,
    "Matrix": sp.Matrix,
    "Eq": sp.Eq,
    "Ne": sp.Ne,
    "Lt": sp.Lt,
    "Le": sp.Le,
    "Gt": sp.Gt,
    "Ge": sp.Ge,
}


def _log10_fn(x: Any) -> sp.Expr:
    return sp.log(x, 10)


def _log_calc_fn(x: Any, base: Any = 10) -> sp.Expr:
    return sp.log(x, base)


def _factorial_safe(n: Any) -> sp.Expr:
    val = sp.sympify(n)
    if val.is_number and val.is_real and float(val) > 500:
        raise MathValidationError("Factorial input exceeds the safe calculation limit (max 500).")
    return sp.factorial(val)


BASE_SAFE_LOCALS: dict[str, Any] = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "csc": sp.csc,
    "sec": sp.sec,
    "cot": sp.cot,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "arcsin": sp.asin,
    "arccos": sp.acos,
    "arctan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "sqrt": sp.sqrt,
    "cbrt": sp.cbrt,
    "root": sp.root,
    "ln": sp.log,
    "log": sp.log,
    "log10": _log10_fn,
    "exp": sp.exp,
    "abs": sp.Abs,
    "Abs": sp.Abs,
    "factorial": _factorial_safe,
    "binomial": sp.binomial,
    "gcd": sp.gcd,
    "lcm": sp.lcm,
    "floor": sp.floor,
    "ceiling": sp.ceiling,
    "ceil": sp.ceiling,
    "mod": sp.Mod,
    "Mod": sp.Mod,
    "pi": sp.pi,
    "E": sp.E,
    "e": sp.E,
    "I": sp.I,
    "i": sp.I,
    "oo": sp.oo,
    "inf": sp.oo,
    "infinity": sp.oo,
    "Matrix": sp.Matrix,
    "x": sp.Symbol("x"),
    "y": sp.Symbol("y"),
    "z": sp.Symbol("z"),
    "t": sp.Symbol("t"),
    "n": sp.Symbol("n"),
    "k": sp.Symbol("k"),
    "a": sp.Symbol("a"),
    "b": sp.Symbol("b"),
    "c": sp.Symbol("c"),
}


def normalize_math_text(raw: str) -> str:
    """Normalize unicode operators and common human notation into SymPy-friendly text."""
    text = raw.strip()
    replacements = {
        "×": "*",
        "·": "*",
        "÷": "/",
        "−": "-",
        "–": "-",
        "²": "^2",
        "³": "^3",
        "¹": "^1",
        "π": "pi",
        "∞": "oo",
        "√(": "sqrt(",
        "≤": "<=",
        "≥": ">=",
        "≠": "!=",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)

    # Replace √<number_or_symbol> e.g. √16 or √x
    text = re.sub(r"√([a-zA-Z0-9_.]+)", r"sqrt(\1)", text)

    # Replace postfix factorial like 5! or (n+1)!
    text = re.sub(r"(\d+|[a-zA-Z])\s*!", r"factorial(\1)", text)

    # Replace percentage phrases: "25% of 800" -> "(25/100)*(800)"
    text = re.sub(
        r"(\d+(?:\.\d+)?)\s*%\s+of\s+([0-9.+\-*/^() ]+)",
        r"((\1)/100)*(\2)",
        text,
        flags=re.IGNORECASE,
    )
    # Standalone percentages like 25% -> (25/100)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"((\1)/100)", text)

    # Strip leading "y =" or "f(x) =" for graphing/function expressions if needed by callers
    return text.strip()


def safe_parse_expr(
    raw: str,
    *,
    extra_locals: dict[str, Any] | None = None,
    calculator_mode: bool = False,
) -> sp.Expr:
    """Safely parse a mathematical expression using SymPy with restricted globals/locals."""
    cleaned = validate_math_text(raw)
    normalized = normalize_math_text(cleaned)

    local_dict = dict(BASE_SAFE_LOCALS)
    if calculator_mode:
        local_dict["log"] = _log_calc_fn
    if extra_locals:
        local_dict.update(extra_locals)

    # Auto-register single-letter variables present in expression (except reserved names)
    for token in set(re.findall(r"\b([a-zA-Z])\b", normalized)):
        if token not in local_dict:
            local_dict[token] = sp.Symbol(token)

    try:
        expr = parse_expr(
            normalized,
            local_dict=local_dict,
            global_dict=SAFE_GLOBALS,
            transformations=SAFE_TRANSFORMATIONS,
            evaluate=True,
        )
    except MathValidationError:
        raise
    except Exception as exc:
        raise MathValidationError("Unable to interpret this mathematical expression. Please check your equation.") from exc

    if expr is None or isinstance(expr, (dict, set)):
        raise MathValidationError("Unable to interpret this mathematical expression. Please check your equation.")
    return expr


def safe_parse_equation(raw: str) -> sp.Relational | sp.Expr:
    """Safely parse an equation (LHS = RHS) or inequality (LHS <= RHS, etc.)."""
    cleaned = validate_math_text(raw)
    normalized = normalize_math_text(cleaned)

    # Inequalities
    for op, rel_cls in [("<=", sp.Le), (">=", sp.Ge), ("!=", sp.Ne), ("<", sp.Lt), (">", sp.Gt)]:
        if op in normalized:
            parts = normalized.split(op)
            if len(parts) != 2:
                raise MathValidationError("Unable to interpret inequality. Use a single comparison operator.")
            lhs = safe_parse_expr(parts[0])
            rhs = safe_parse_expr(parts[1])
            return rel_cls(lhs, rhs)

    if "=" in normalized:
        parts = normalized.split("=")
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise MathValidationError("Unable to interpret equation. Ensure it has the form LHS = RHS.")
        lhs = safe_parse_expr(parts[0])
        rhs = safe_parse_expr(parts[1])
        return sp.Eq(lhs, rhs)

    return safe_parse_expr(normalized)


def safe_parse_matrix(raw: str) -> sp.Matrix:
    """Safely parse a matrix such as [[1, 2], [3, 4]]."""
    cleaned = validate_math_text(raw)
    normalized = normalize_math_text(cleaned)
    if normalized.startswith("Matrix("):
        expr = safe_parse_expr(normalized)
    else:
        expr = safe_parse_expr(f"Matrix({normalized})")
    if not isinstance(expr, sp.MatrixBase):
        raise MathValidationError("Expected a valid matrix like [[1, 2], [3, 4]].")
    if expr.rows > 10 or expr.cols > 10:
        raise MathValidationError("Matrix dimensions exceed the maximum supported size (10x10).")
    return sp.Matrix(expr)
