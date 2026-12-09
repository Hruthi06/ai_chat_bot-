"""Safe mathematical function graphing service built on SymPy and NumPy."""

from __future__ import annotations

import math
import re

import numpy as np
import sympy as sp

from app.config import get_settings
from app.schemas.responses import GraphResponse, GraphTrace
from app.utils.parser import safe_parse_expr
from app.utils.validation import MathTimeoutError, MathValidationError, run_with_timeout


def _strip_lhs_function(raw: str) -> str:
    cleaned = raw.strip()
    cleaned = re.sub(r"^(?:y|f\s*\(\s*x\s*\)|g\s*\(\s*x\s*\)|h\s*\(\s*x\s*\))\s*=\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def generate_graph_data(
    expressions: list[str],
    x_min: float = -10.0,
    x_max: float = 10.0,
    num_points: int = 400,
) -> GraphResponse:
    """Safely parse expressions and sample numerical (x, y) coordinates."""
    settings = get_settings()

    def _run() -> GraphResponse:
        x_sym = sp.Symbol("x", real=True)
        xs = np.linspace(x_min, x_max, num_points)
        traces: list[GraphTrace] = []

        for raw_expr in expressions:
            trimmed = raw_expr.strip()
            if not trimmed:
                continue
            body = _strip_lhs_function(trimmed)
            try:
                expr = safe_parse_expr(body, extra_locals={"x": x_sym})
                extra_syms = expr.free_symbols - {x_sym}
                if extra_syms:
                    names = ", ".join(sorted(s.name for s in extra_syms))
                    raise MathValidationError(
                        f"Graphing currently supports functions of x only. Unexpected symbol(s): {names}."
                    )

                fn = sp.lambdify(x_sym, expr, modules=["numpy"])
                with np.errstate(all="ignore"):
                    raw_y = fn(xs)

                # Broadcast constant expressions (e.g. y = 5)
                if np.isscalar(raw_y) or (isinstance(raw_y, np.ndarray) and raw_y.ndim == 0):
                    raw_y = np.full_like(xs, float(np.real(raw_y)), dtype=float)

                y_list: list[float | None] = []
                span = max(1.0, abs(x_max - x_min))
                jump_threshold = 200.0 * span

                prev_val: float | None = None
                for val in raw_y:
                    try:
                        if isinstance(val, (complex, np.complexfloating)):
                            if abs(val.imag) > 1e-7:
                                y_list.append(None)
                                prev_val = None
                                continue
                            fval = float(val.real)
                        else:
                            fval = float(val)

                        if not math.isfinite(fval) or abs(fval) > 1e6:
                            y_list.append(None)
                            prev_val = None
                            continue

                        # Break vertical asymptote jumps (e.g., 1/x, tan(x))
                        if prev_val is not None and abs(fval - prev_val) > jump_threshold and (fval * prev_val < 0):
                            y_list.append(None)
                        else:
                            y_list.append(round(fval, 6))
                        prev_val = fval
                    except Exception:
                        y_list.append(None)
                        prev_val = None

                if all(v is None for v in y_list):
                    traces.append(
                        GraphTrace(
                            expression=trimmed,
                            label=f"y = {body}",
                            latex=f"y = {sp.latex(expr)}",
                            x=[],
                            y=[],
                            valid=False,
                            error=f"Expression '{trimmed}' has no real values in [{x_min}, {x_max}].",
                        )
                    )
                else:
                    traces.append(
                        GraphTrace(
                            expression=trimmed,
                            label=f"y = {body}",
                            latex=f"y = {sp.latex(expr)}",
                            x=[round(float(xv), 6) for xv in xs],
                            y=y_list,
                            valid=True,
                        )
                    )
            except MathValidationError as exc:
                traces.append(
                    GraphTrace(
                        expression=trimmed,
                        label=trimmed,
                        x=[],
                        y=[],
                        valid=False,
                        error=str(exc),
                    )
                )
            except Exception:
                traces.append(
                    GraphTrace(
                        expression=trimmed,
                        label=trimmed,
                        x=[],
                        y=[],
                        valid=False,
                        error=f"Unable to plot '{trimmed}'. Please verify the expression syntax.",
                    )
                )

        return GraphResponse(traces=traces, x_min=x_min, x_max=x_max)

    try:
        return run_with_timeout(_run, settings.math_timeout_seconds)
    except MathTimeoutError as exc:
        raise exc
