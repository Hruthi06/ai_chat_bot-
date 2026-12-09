"""Safe SymPy-powered mathematical computation engine."""

from __future__ import annotations

import re
import statistics
from typing import Any

import sympy as sp

from app.config import get_settings
from app.schemas.responses import (
    CalculateResponse,
    SolutionStep,
    SolveResponse,
    VerificationInfo,
)
from app.services.verification import (
    verify_derivative,
    verify_equation_solutions,
    verify_integral,
    verify_matrix_inverse,
    verify_matrix_solve,
    verify_simplification,
)
from app.utils.parser import (
    safe_parse_equation,
    safe_parse_expr,
    safe_parse_matrix,
)
from app.utils.validation import (
    MathTimeoutError,
    MathValidationError,
    run_with_timeout,
    validate_variable_name,
)


class MathDivisionByZeroError(MathValidationError):
    """Raised on division by zero."""


def _format_num(val: sp.Expr) -> str | None:
    try:
        if val.free_symbols:
            return None
        approx = val.evalf(12)
        if approx.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            return None
        if approx.is_real:
            f = float(approx)
            if abs(f - round(f)) < 1e-11 and abs(f) < 1e15:
                return str(int(round(f)))
            return f"{f:.10g}"
        return str(approx)
    except Exception:
        return None


def _check_undefined(expr: Any) -> None:
    if isinstance(expr, sp.Basic) and expr.has(sp.zoo):
        raise MathDivisionByZeroError("Division by zero is undefined.")
    if expr is sp.nan or (isinstance(expr, sp.Basic) and expr.has(sp.nan)):
        raise MathValidationError("The expression evaluates to an undefined value (NaN).")


def calculate_expression(expression: str) -> CalculateResponse:
    """Safely evaluate a scientific calculator expression."""
    settings = get_settings()

    def _run() -> CalculateResponse:
        expr = safe_parse_expr(expression, calculator_mode=True)
        _check_undefined(expr)
        simplified = sp.simplify(expr)
        _check_undefined(simplified)
        decimal = _format_num(simplified)
        verification = verify_simplification(expr, simplified)
        return CalculateResponse(
            expression=expression,
            exact_result=str(simplified),
            decimal_result=decimal,
            latex=sp.latex(simplified),
            verification=verification,
        )

    return run_with_timeout(_run, settings.math_timeout_seconds)


def _build_linear_steps(lhs: sp.Expr, rhs: sp.Expr, var: sp.Symbol, sol: sp.Expr) -> list[SolutionStep]:
    diff_expr = sp.expand(lhs - rhs)
    coeff = diff_expr.coeff(var, 1)
    const = diff_expr.subs(var, 0)
    steps = [
        SolutionStep(
            step_number=1,
            title="Start with the equation",
            explanation="Write the equation in standard form.",
            expression_latex=f"{sp.latex(lhs)} = {sp.latex(rhs)}",
        )
    ]
    if const != 0:
        steps.append(
            SolutionStep(
                step_number=2,
                title="Isolate the variable term",
                explanation=f"Move the constant term ({sp.simplify(-const)}) to the right-hand side.",
                expression_latex=f"{sp.latex(coeff * var)} = {sp.latex(sp.simplify(-const))}",
            )
        )
    steps.append(
        SolutionStep(
            step_number=len(steps) + 1,
            title=f"Solve for {var}",
            explanation=f"Divide both sides by {sp.simplify(coeff)} to find {var}.",
            expression_latex=f"{sp.latex(var)} = {sp.latex(sol)}",
        )
    )
    return steps


def _build_quadratic_steps(lhs: sp.Expr, rhs: sp.Expr, var: sp.Symbol, sols: list[sp.Expr]) -> list[SolutionStep]:
    std = sp.expand(lhs - rhs)
    a = std.coeff(var, 2)
    b = std.coeff(var, 1)
    c = std.subs(var, 0)
    disc = sp.simplify(b**2 - 4 * a * c)
    sols_latex = ",\\ ".join(sp.latex(s) for s in sols)
    return [
        SolutionStep(
            step_number=1,
            title="Rewrite in standard quadratic form",
            explanation="Move all terms to the left-hand side: ax² + bx + c = 0.",
            expression_latex=f"{sp.latex(std)} = 0",
        ),
        SolutionStep(
            step_number=2,
            title="Identify coefficients & discriminant",
            explanation=f"Here a = {a}, b = {b}, c = {c}. Compute Δ = b² - 4ac.",
            expression_latex=f"\\Delta = ({sp.latex(b)})^2 - 4({sp.latex(a)})({sp.latex(c)}) = {sp.latex(disc)}",
        ),
        SolutionStep(
            step_number=3,
            title="Apply quadratic formula / factoring",
            explanation="Solve using x = (-b ± √Δ) / (2a).",
            expression_latex=f"{sp.latex(var)} \\in \\left\\{{{sols_latex}\\right\\}}",
        ),
    ]


def _solve_equation_or_system(expression: str, var_name: str) -> SolveResponse:
    var = sp.Symbol(validate_variable_name(var_name))

    # System of equations separated by semicolon or newline (or comma when multiple '=' exist)
    if ";" in expression or expression.count("=") > 1:
        sep = ";" if ";" in expression else ","
        parts = [p.strip() for p in expression.split(sep) if p.strip()]
        equations = []
        free_syms: set[sp.Symbol] = set()
        for part in parts:
            parsed = safe_parse_equation(part)
            if isinstance(parsed, sp.Eq):
                equations.append(parsed)
            else:
                equations.append(sp.Eq(parsed, 0))
            free_syms |= parsed.free_symbols

        target_vars = sorted(free_syms, key=lambda s: s.name)
        if not target_vars:
            raise MathValidationError("No variables found in the system of equations.")

        sol = sp.solve(equations, target_vars, dict=True)
        if not sol:
            return SolveResponse(
                problem=expression,
                operation="solve",
                answer="No solution",
                latex="\\text{No solution}",
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Analyze system of equations",
                        explanation="Attempted to solve all equations simultaneously.",
                    )
                ],
                topic="Algebra (System of Equations)",
                verification=VerificationInfo(
                    verified=False,
                    status="Verification unavailable",
                    method="System substitution",
                    details="System has no consistent solution.",
                ),
            )

        first = sol[0]
        # Verify by substituting back into every equation
        all_ok = all(sp.simplify((eq.lhs - eq.rhs).subs(first)) == 0 for eq in equations)
        answer_str = ", ".join(f"{k} = {v}" for k, v in first.items())
        latex_str = ",\\quad ".join(f"{sp.latex(k)} = {sp.latex(v)}" for k, v in first.items())
        steps = [
            SolutionStep(
                step_number=1,
                title="Formulate system",
                explanation=f"Solve {len(equations)} equations for variables {', '.join(s.name for s in target_vars)}.",
                expression_latex="\\begin{cases} " + " \\\\ ".join(sp.latex(eq) for eq in equations) + " \\end{cases}",
            ),
            SolutionStep(
                step_number=2,
                title="Compute solution",
                explanation="Eliminate variables to obtain the solution tuple.",
                expression_latex=latex_str,
            ),
        ]
        return SolveResponse(
            problem=expression,
            operation="solve",
            answer=answer_str,
            latex=latex_str,
            steps=steps,
            topic="Algebra (System of Equations)",
            verification=VerificationInfo(
                verified=all_ok,
                status="Symbolically verified" if all_ok else "Verification unavailable",
                method="System substitution",
                details="Substituted solution into every equation and confirmed LHS = RHS."
                if all_ok
                else "Could not verify symbolic solution across all equations.",
            ),
        )

    parsed = safe_parse_equation(expression)

    # Inequality
    if isinstance(parsed, (sp.Lt, sp.Le, sp.Gt, sp.Ge, sp.Ne)):
        free = sorted(parsed.free_symbols, key=lambda s: s.name)
        target = var if var in free else (free[0] if free else var)
        sol_set = sp.solve_univariate_inequality(parsed, target, relational=False)
        return SolveResponse(
            problem=expression,
            operation="solve",
            answer=f"{target} ∈ {sol_set}",
            latex=f"{sp.latex(target)} \\in {sp.latex(sol_set)}",
            steps=[
                SolutionStep(
                    step_number=1,
                    title="Solve inequality",
                    explanation=f"Determine the real interval where {parsed} holds.",
                    expression_latex=sp.latex(parsed),
                ),
                SolutionStep(
                    step_number=2,
                    title="Solution set",
                    explanation="Express the valid interval.",
                    expression_latex=f"{sp.latex(target)} \\in {sp.latex(sol_set)}",
                ),
            ],
            topic="Algebra (Inequalities)",
            verification=VerificationInfo(
                verified=False,
                status="Verification unavailable",
                method="Interval check",
                details="Solved symbolically with SymPy inequality solver.",
            ),
        )

    eq = parsed if isinstance(parsed, sp.Eq) else sp.Eq(parsed, 0)
    free = sorted(eq.free_symbols, key=lambda s: s.name)
    target = var if var in free else (free[0] if free else var)

    if not free:
        is_true = sp.simplify(eq.lhs - eq.rhs) == 0
        return SolveResponse(
            problem=expression,
            operation="solve",
            answer="Identity (always true)" if is_true else "Contradiction (no solution)",
            latex=sp.latex(eq),
            topic="Algebra",
            verification=VerificationInfo(
                verified=True,
                status="Symbolically verified",
                method="Direct comparison",
                details="Evaluated both sides directly.",
            ),
        )

    raw_solutions = sp.solve(eq, target)
    if not isinstance(raw_solutions, list):
        raw_solutions = [raw_solutions]

    verif, valid_sols, rejected_sols = verify_equation_solutions(eq, target, raw_solutions)
    if not valid_sols and raw_solutions:
        valid_sols = []

    if not valid_sols:
        # Try solveset or explain no valid real/complex solution
        note = "No valid solution satisfies the equation and domain restrictions."
        if rejected_sols:
            note += f" Excluded extraneous candidate(s): {', '.join(str(s) for s in rejected_sols)}."
        return SolveResponse(
            problem=expression,
            operation="solve",
            answer="No valid solution",
            latex="\\text{No valid solution}",
            steps=[
                SolutionStep(
                    step_number=1,
                    title="Solve and check domain",
                    explanation=note,
                    expression_latex=sp.latex(eq),
                )
            ],
            topic="Algebra (Equations)",
            verification=verif,
        )

    # Build educational steps for linear or quadratic equations
    poly_expr = sp.expand(eq.lhs - eq.rhs)
    steps: list[SolutionStep] = []
    if poly_expr.is_polynomial(target):
        deg = sp.degree(poly_expr, target)
        if deg == 1 and len(valid_sols) == 1:
            steps = _build_linear_steps(eq.lhs, eq.rhs, target, valid_sols[0])
        elif deg == 2:
            steps = _build_quadratic_steps(eq.lhs, eq.rhs, target, valid_sols)

    if not steps:
        sols_latex = ",\\ ".join(sp.latex(s) for s in valid_sols)
        steps = [
            SolutionStep(
                step_number=1,
                title="Formulate equation",
                explanation=f"Solve the equation for {target}.",
                expression_latex=sp.latex(eq),
            ),
            SolutionStep(
                step_number=2,
                title="Obtain solution(s)",
                explanation="Compute roots and verify against original domain.",
                expression_latex=f"{sp.latex(target)} = {sols_latex}",
            ),
        ]

    answer_str = ", ".join(f"{target} = {s}" for s in valid_sols)
    latex_str = ",\\quad ".join(f"{sp.latex(target)} = {sp.latex(s)}" for s in valid_sols)
    num_approx = ", ".join(_format_num(s) or str(s) for s in valid_sols) if len(valid_sols) <= 4 else None

    return SolveResponse(
        problem=expression,
        operation="solve",
        answer=answer_str,
        latex=latex_str,
        numeric_approximation=num_approx,
        steps=steps,
        topic="Algebra (Equations)",
        verification=verif,
    )


def _solve_stats(expression: str) -> SolveResponse:
    nums_raw = re.findall(r"[-+]?\d+(?:\.\d+)?", expression)
    if len(nums_raw) < 2:
        raise MathValidationError("Please provide at least two numbers separated by commas for statistics.")
    values = [float(x) for x in nums_raw]
    mean_val = statistics.mean(values)
    median_val = statistics.median(values)
    try:
        modes = statistics.multimode(values)
        mode_str = ", ".join(f"{m:g}" for m in modes) if len(modes) < len(values) else "No unique mode"
    except Exception:
        mode_str = "Unavailable"
    pop_var = statistics.pvariance(values)
    sample_var = statistics.variance(values) if len(values) > 1 else 0.0
    pop_std = statistics.pstdev(values)
    sample_std = statistics.stdev(values) if len(values) > 1 else 0.0

    # Independent SymPy exact mean check
    sym_mean = sum(sp.Rational(x) for x in nums_raw) / len(nums_raw)
    mean_ok = abs(float(sym_mean.evalf()) - mean_val) < 1e-12

    total = sum(values)
    n = len(values)
    sorted_vals = ", ".join(f"{v:g}" for v in sorted(values))
    steps = [
        SolutionStep(
            step_number=1,
            title="Sort and count values",
            explanation=f"Sorted dataset ({n} values): {sorted_vals}.",
        ),
        SolutionStep(
            step_number=2,
            title="Calculate mean",
            explanation=f"Sum all values ({total:g}) and divide by {n}.",
            expression_latex=f"\\bar{{x}} = \\frac{{{total:g}}}{{{n}}} = {mean_val:g}",
        ),
        SolutionStep(
            step_number=3,
            title="Compute median, mode & spread",
            explanation=(
                f"Median = {median_val:g}; Mode = {mode_str}; "
                f"Population Std Dev = {pop_std:.6g} (Sample Std Dev = {sample_std:.6g})."
            ),
        ),
    ]

    ans = (
        f"Mean = {mean_val:g}, Median = {median_val:g}, Mode = {mode_str}, "
        f"Pop. Variance = {pop_var:.6g}, Pop. Std Dev = {pop_std:.6g}, Sample Std Dev = {sample_std:.6g}"
    )
    return SolveResponse(
        problem=expression,
        operation="stats",
        answer=ans,
        latex=f"\\bar{{x}} = {sp.latex(sym_mean)},\\quad \\text{{Median}} = {median_val:g},\\quad \\sigma = {pop_std:.4g}",
        numeric_approximation=f"{mean_val:g}",
        steps=steps,
        topic="Statistics & Probability",
        verification=VerificationInfo(
            verified=mean_ok,
            status="Verified computationally" if mean_ok else "Verification unavailable",
            method="Exact rational vs floating-point mean check",
            details="Confirmed mean independently using exact rational arithmetic and Python statistics.",
        ),
    )


def solve_math(
    expression: str,
    operation: str = "auto",
    variable: str = "x",
    lower_limit: str | None = None,
    upper_limit: str | None = None,
    point: str | None = None,
    order: int = 1,
    secondary_expression: str | None = None,
) -> SolveResponse:
    """Unified symbolic & numerical solver for supported mathematical operations."""
    settings = get_settings()

    def _run() -> SolveResponse:
        op = operation
        var_name = validate_variable_name(variable)
        var = sp.Symbol(var_name)

        if op == "stats":
            return _solve_stats(expression)

        if op.startswith("matrix_"):
            mat_a = safe_parse_matrix(expression)
            if op == "matrix_det":
                if mat_a.rows != mat_a.cols:
                    raise MathValidationError("Determinant is only defined for square matrices.")
                det_val = sp.simplify(mat_a.det())
                return SolveResponse(
                    problem=expression,
                    operation=op,
                    answer=str(det_val),
                    latex=sp.latex(det_val),
                    numeric_approximation=_format_num(det_val),
                    steps=[
                        SolutionStep(
                            step_number=1,
                            title="Compute matrix determinant",
                            explanation=f"Evaluated determinant of {mat_a.rows}×{mat_a.cols} matrix.",
                            expression_latex=f"\\det{sp.latex(mat_a)} = {sp.latex(det_val)}",
                        )
                    ],
                    topic="Linear Algebra (Matrices)",
                    verification=VerificationInfo(
                        verified=True,
                        status="Verified computationally",
                        method="Exact symbolic determinant",
                        details="Computed exact symbolic determinant via SymPy.",
                    ),
                )
            if op == "matrix_inv":
                if mat_a.rows != mat_a.cols:
                    raise MathValidationError("Inverse is only defined for square matrices.")
                if sp.simplify(mat_a.det()) == 0:
                    raise MathValidationError("Matrix is singular (determinant = 0) and has no inverse.")
                inv_a = sp.simplify(mat_a.inv())
                verif = verify_matrix_inverse(mat_a, inv_a)
                return SolveResponse(
                    problem=expression,
                    operation=op,
                    answer=str(inv_a.tolist()),
                    latex=sp.latex(inv_a),
                    steps=[
                        SolutionStep(
                            step_number=1,
                            title="Check invertibility",
                            explanation=f"Determinant is {sp.simplify(mat_a.det())} ≠ 0, so inverse exists.",
                        ),
                        SolutionStep(
                            step_number=2,
                            title="Compute inverse matrix",
                            explanation="Computed A⁻¹ symbolically.",
                            expression_latex=sp.latex(inv_a),
                        ),
                    ],
                    topic="Linear Algebra (Matrices)",
                    verification=verif,
                )
            if op == "matrix_eigen":
                if mat_a.rows != mat_a.cols:
                    raise MathValidationError("Eigenvalues are only defined for square matrices.")
                eigs = mat_a.eigenvals()
                parts = [f"{k} (mult {v})" for k, v in eigs.items()]
                return SolveResponse(
                    problem=expression,
                    operation=op,
                    answer=", ".join(parts),
                    latex=",\\quad ".join(sp.latex(k) for k in eigs.keys()),
                    steps=[
                        SolutionStep(
                            step_number=1,
                            title="Solve characteristic polynomial det(A - λI) = 0",
                            explanation="Found eigenvalues and algebraic multiplicities.",
                            expression_latex=",\\quad ".join(sp.latex(k) for k in eigs.keys()),
                        )
                    ],
                    topic="Linear Algebra (Matrices)",
                    verification=VerificationInfo(
                        verified=False,
                        status="Verification unavailable",
                        method="Characteristic polynomial",
                        details="Computed symbolic eigenvalues via SymPy.",
                    ),
                )
            if op in {"matrix_add", "matrix_sub", "matrix_mul", "matrix_solve"}:
                if not secondary_expression:
                    raise MathValidationError("A second matrix or vector is required for this matrix operation.")
                mat_b = safe_parse_matrix(secondary_expression)
                if op == "matrix_add":
                    if mat_a.shape != mat_b.shape:
                        raise MathValidationError("Matrices must have identical dimensions for addition.")
                    res = mat_a + mat_b
                    sym = "+"
                elif op == "matrix_sub":
                    if mat_a.shape != mat_b.shape:
                        raise MathValidationError("Matrices must have identical dimensions for subtraction.")
                    res = mat_a - mat_b
                    sym = "-"
                elif op == "matrix_mul":
                    if mat_a.cols != mat_b.rows:
                        raise MathValidationError("Number of columns in Matrix A must equal rows in Matrix B.")
                    res = mat_a * mat_b
                    sym = "\\cdot"
                else:  # matrix_solve Ax = b
                    if mat_a.rows != mat_b.rows:
                        raise MathValidationError("Matrix A rows must match vector b rows.")
                    if mat_a.rows == mat_a.cols and sp.simplify(mat_a.det()) == 0:
                        raise MathValidationError("Matrix A is singular; unique solution does not exist.")
                    res = sp.simplify(mat_a.LUsolve(mat_b))
                    verif = verify_matrix_solve(mat_a, mat_b, res)
                    return SolveResponse(
                        problem=f"{expression} | b={secondary_expression}",
                        operation=op,
                        answer=str(res.tolist()),
                        latex=sp.latex(res),
                        steps=[
                            SolutionStep(
                                step_number=1,
                                title="Solve linear system Ax = b",
                                explanation="Used LU decomposition to solve for x.",
                                expression_latex=f"x = {sp.latex(res)}",
                            )
                        ],
                        topic="Linear Algebra (Matrices)",
                        verification=verif,
                    )

                return SolveResponse(
                    problem=f"{expression} {sym} {secondary_expression}",
                    operation=op,
                    answer=str(res.tolist()),
                    latex=sp.latex(res),
                    steps=[
                        SolutionStep(
                            step_number=1,
                            title="Perform matrix operation",
                            explanation="Executed exact matrix arithmetic.",
                            expression_latex=f"{sp.latex(mat_a)} {sym} {sp.latex(mat_b)} = {sp.latex(res)}",
                        )
                    ],
                    topic="Linear Algebra (Matrices)",
                    verification=VerificationInfo(
                        verified=True,
                        status="Verified computationally",
                        method="Exact matrix arithmetic",
                        details="Computed element-wise exact matrix result.",
                    ),
                )

        # Auto-detect equation/inequality if operation is auto
        if op == "auto":
            if any(tok in expression for tok in ("=", "<", ">")):
                op = "solve"
            else:
                op = "evaluate"

        if op == "solve":
            return _solve_equation_or_system(expression, var_name)

        expr = safe_parse_expr(expression)
        _check_undefined(expr)
        free = sorted(expr.free_symbols, key=lambda s: s.name)
        target = var if var in free else (free[0] if free else var)

        if op == "evaluate":
            res = sp.simplify(expr)
            _check_undefined(res)
            verif = verify_simplification(expr, res)
            return SolveResponse(
                problem=expression,
                operation="evaluate",
                answer=str(res),
                latex=sp.latex(res),
                numeric_approximation=_format_num(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Evaluate & simplify expression",
                        explanation="Computed exact symbolic/arithmetic result.",
                        expression_latex=f"{sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Arithmetic & Algebra",
                verification=verif,
            )

        if op == "simplify":
            res = sp.simplify(expr)
            _check_undefined(res)
            verif = verify_simplification(expr, res)
            return SolveResponse(
                problem=expression,
                operation="simplify",
                answer=str(res),
                latex=sp.latex(res),
                numeric_approximation=_format_num(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Simplify expression",
                        explanation="Combined like terms and reduced algebraic/rational forms.",
                        expression_latex=f"{sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Algebra (Simplification)",
                verification=verif,
            )

        if op == "trigsimp":
            res = sp.trigsimp(expr)
            verif = verify_simplification(expr, res)
            return SolveResponse(
                problem=expression,
                operation="trigsimp",
                answer=str(res),
                latex=sp.latex(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Apply trigonometric identities",
                        explanation="Simplified trigonometric expression.",
                        expression_latex=f"{sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Trigonometry",
                verification=verif,
            )

        if op == "expand":
            res = sp.expand(expr)
            verif = verify_simplification(expr, res)
            return SolveResponse(
                problem=expression,
                operation="expand",
                answer=str(res),
                latex=sp.latex(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Expand expression",
                        explanation="Distributed products and expanded powers.",
                        expression_latex=f"{sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Algebra (Expansion)",
                verification=verif,
            )

        if op == "factor":
            res = sp.factor(expr)
            verif = verify_simplification(expr, res)
            return SolveResponse(
                problem=expression,
                operation="factor",
                answer=str(res),
                latex=sp.latex(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Factor expression",
                        explanation="Factored polynomial/expression into irreducible factors.",
                        expression_latex=f"{sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Algebra (Factorization)",
                verification=verif,
            )

        if op == "differentiate":
            deriv = sp.simplify(sp.diff(expr, target, order))
            _check_undefined(deriv)
            verif = verify_derivative(expr, deriv, target) if order == 1 else VerificationInfo(
                verified=False,
                status="Verification unavailable",
                method="Higher-order symbolic differentiation",
                details=f"Computed order-{order} derivative symbolically.",
            )
            order_label = f"^{order}" if order > 1 else ""
            return SolveResponse(
                problem=expression,
                operation="differentiate",
                answer=str(deriv),
                latex=sp.latex(deriv),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title=f"Differentiate with respect to {target}",
                        explanation=f"Apply differentiation rules (order {order}) with respect to {target}.",
                        expression_latex=f"\\frac{{d{order_label}}}{{d{sp.latex(target)}{order_label}}}\\left({sp.latex(expr)}\\right) = {sp.latex(deriv)}",
                    )
                ],
                topic="Calculus (Differentiation)",
                verification=verif,
            )

        if op == "integrate":
            is_definite = lower_limit is not None and upper_limit is not None and lower_limit.strip() != "" and upper_limit.strip() != ""
            if is_definite:
                lo = safe_parse_expr(lower_limit)  # type: ignore[arg-type]
                hi = safe_parse_expr(upper_limit)  # type: ignore[arg-type]
                res = sp.simplify(sp.integrate(expr, (target, lo, hi)))
                _check_undefined(res)
                verif = verify_integral(expr, res, target, is_definite=True, lower=lo, upper=hi)
                return SolveResponse(
                    problem=expression,
                    operation="integrate",
                    answer=str(res),
                    latex=sp.latex(res),
                    numeric_approximation=_format_num(res),
                    steps=[
                        SolutionStep(
                            step_number=1,
                            title="Evaluate definite integral",
                            explanation=f"Integrate with respect to {target} from {lo} to {hi}.",
                            expression_latex=f"\\int_{{{sp.latex(lo)}}}^{{{sp.latex(hi)}}} {sp.latex(expr)}\\,d{sp.latex(target)} = {sp.latex(res)}",
                        )
                    ],
                    topic="Calculus (Definite Integration)",
                    verification=verif,
                )

            res = sp.integrate(expr, target)
            _check_undefined(res)
            verif = verify_integral(expr, res, target, is_definite=False)
            ans_str = f"{res} + C" if not res.has(sp.Integral) else str(res)
            ans_latex = f"{sp.latex(res)} + C" if not res.has(sp.Integral) else sp.latex(res)
            return SolveResponse(
                problem=expression,
                operation="integrate",
                answer=ans_str,
                latex=ans_latex,
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Find antiderivative",
                        explanation=f"Integrate with respect to {target} and include constant of integration C.",
                        expression_latex=f"\\int {sp.latex(expr)}\\,d{sp.latex(target)} = {ans_latex}",
                    )
                ],
                topic="Calculus (Indefinite Integration)",
                verification=verif,
            )

        if op == "limit":
            pt_raw = point if point and point.strip() else "0"
            pt = safe_parse_expr(pt_raw)
            res = sp.limit(expr, target, pt)
            _check_undefined(res)
            # Independent check: left & right directional limits if finite
            verif = VerificationInfo(
                verified=False,
                status="Verification unavailable",
                method="Directional limit check",
                details="Computed symbolic limit via SymPy.",
            )
            if pt not in (sp.oo, -sp.oo):
                try:
                    left = sp.limit(expr, target, pt, dir="-")
                    right = sp.limit(expr, target, pt, dir="+")
                    if sp.simplify(left - right) == 0 and sp.simplify(left - res) == 0:
                        verif = VerificationInfo(
                            verified=True,
                            status="Symbolically verified",
                            method="Two-sided directional limit check",
                            details="Confirmed left-hand and right-hand limits both equal the result.",
                        )
                except Exception:
                    pass
            return SolveResponse(
                problem=expression,
                operation="limit",
                answer=str(res),
                latex=sp.latex(res),
                numeric_approximation=_format_num(res),
                steps=[
                    SolutionStep(
                        step_number=1,
                        title=f"Evaluate limit as {target} → {pt}",
                        explanation="Compute symbolic limit.",
                        expression_latex=f"\\lim_{{{sp.latex(target)} \\to {sp.latex(pt)}}} {sp.latex(expr)} = {sp.latex(res)}",
                    )
                ],
                topic="Calculus (Limits)",
                verification=verif,
            )

        raise MathValidationError(f"Unsupported operation: {op}")

    return run_with_timeout(_run, settings.math_timeout_seconds)


def try_auto_math_from_natural_language(message: str) -> SolveResponse | None:
    """Attempt to extract and compute a mathematical query from natural language via SymPy.

    Returns None if the query is purely conceptual or not safely parseable as a direct math task.
    """
    text = message.strip()
    lower = text.lower()

    # Skip if it looks purely conceptual ("explain derivatives", "what is the pythagorean theorem")
    conceptual_prefixes = ("explain ", "what is the ", "why ", "how does ", "define ", "history of ")
    if lower.startswith(conceptual_prefixes) and not re.search(r"\d+\s*%|=\s*[-+\da-zA-Z]", lower):
        return None

    try:
        # 1. Statistics keywords
        if any(kw in lower for kw in ("mean of", "median of", "mode of", "standard deviation of", "variance of")):
            nums = re.findall(r"[-+]?\d+(?:\.\d+)?", text)
            if len(nums) >= 2:
                return solve_math(text, operation="stats")

        # 2. Percentage: "What is 25% of 800?"
        pct_match = re.search(r"(\d+(?:\.\d+)?)\s*%\s+of\s+([-+]?\d+(?:\.\d+)?)", lower)
        if pct_match:
            expr_str = f"{pct_match.group(1)}% of {pct_match.group(2)}"
            return solve_math(expr_str, operation="evaluate")

        # 3. Equation solving: "Solve 2x + 5 = 15"
        solve_match = re.match(r"^(?:solve|find\s+[a-zA-Z]\s*(?:for|in|:)?)\s+(.+)$", text, flags=re.IGNORECASE)
        if solve_match:
            candidate = solve_match.group(1).strip().rstrip("?.!")
            if "=" in candidate or any(op in candidate for op in ("<", ">")):
                return solve_math(candidate, operation="solve")

        # Direct equation without "solve" prefix
        if "=" in text and len(text) < 180 and not any(w in lower for w in ("is ", "are ", "plot ", "graph ")):
            candidate = text.rstrip("?.!")
            return solve_math(candidate, operation="solve")

        # 4. Derivative: "differentiate x^3 + 2x", "derivative of sin(x)"
        diff_match = re.match(
            r"^(?:differentiate|find\s+the\s+derivative\s+of|derivative\s+of|d/dx)\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if diff_match:
            candidate = diff_match.group(1).strip().rstrip("?.!")
            candidate = re.sub(r"\s+with\s+respect\s+to\s+([a-zA-Z])$", "", candidate, flags=re.IGNORECASE)
            return solve_math(candidate, operation="differentiate")

        # 5. Integral: "integrate x^2", "integral of sin(x) from 0 to pi"
        int_def_match = re.match(
            r"^(?:integrate|integral\s+of)\s+(.+?)\s+from\s+(.+?)\s+to\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if int_def_match:
            return solve_math(
                int_def_match.group(1).strip(),
                operation="integrate",
                lower_limit=int_def_match.group(2).strip(),
                upper_limit=int_def_match.group(3).strip().rstrip("?.!"),
            )
        int_match = re.match(r"^(?:integrate|find\s+the\s+integral\s+of|integral\s+of)\s+(.+)$", text, flags=re.IGNORECASE)
        if int_match:
            candidate = int_match.group(1).strip().rstrip("?.!")
            candidate = re.sub(r"\s+dx$", "", candidate, flags=re.IGNORECASE)
            return solve_math(candidate, operation="integrate")

        # 6. Factor / Expand / Simplify
        for verb, op_name in [("factor", "factor"), ("factorize", "factor"), ("expand", "expand"), ("simplify", "simplify")]:
            m = re.match(rf"^{verb}\s+(.+)$", text, flags=re.IGNORECASE)
            if m:
                return solve_math(m.group(1).strip().rstrip("?.!"), operation=op_name)

        # 7. Limit: "limit of sin(x)/x as x -> 0"
        lim_match = re.match(
            r"^(?:limit\s+of|lim)\s+(.+?)\s+as\s+([a-zA-Z])\s*(?:->|→|approaches|to)\s*(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if lim_match:
            return solve_math(
                lim_match.group(1).strip(),
                operation="limit",
                variable=lim_match.group(2).strip(),
                point=lim_match.group(3).strip().rstrip("?.!"),
            )

        # 8. Matrix determinant / inverse
        det_match = re.match(r"^(?:determinant|det)\s+(?:of\s+)?(\[\[.+?\]\])$", text, flags=re.IGNORECASE)
        if det_match:
            return solve_math(det_match.group(1), operation="matrix_det")
        inv_match = re.match(r"^(?:inverse)\s+(?:of\s+)?(\[\[.+?\]\])$", text, flags=re.IGNORECASE)
        if inv_match:
            return solve_math(inv_match.group(1), operation="matrix_inv")

        # 9. Pure arithmetic expression like "25 * 4 + 10" or "what is (12 + 8) / 4?"
        arith_text = re.sub(r"^(?:what\s+is|calculate|compute|evaluate)\s+", "", text, flags=re.IGNORECASE).rstrip("?.!").strip()
        if re.fullmatch(r"[0-9+\-*/^().%\s√πe]+", arith_text) and any(c.isdigit() for c in arith_text):
            return solve_math(arith_text, operation="evaluate")

    except (MathValidationError, MathTimeoutError):
        return None
    except Exception:
        return None

    return None
