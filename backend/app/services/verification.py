"""Independent mathematical verification routines.

Never labels an answer as verified unless a verification procedure
has actually been executed and passed.
"""

from __future__ import annotations

import sympy as sp
from app.schemas.responses import VerificationInfo


def _is_close_complex(val: sp.Expr, tol: float = 1e-7) -> bool:
    try:
        num = complex(val.evalf(20))
        return abs(num) < tol
    except Exception:
        return False


def verify_equation_solutions(
    eq: sp.Eq, var: sp.Symbol, solutions: list[sp.Expr]
) -> tuple[VerificationInfo, list[sp.Expr], list[sp.Expr]]:
    """Substitute candidate solutions back into LHS - RHS and verify domain validity.

    Returns:
        (VerificationInfo, valid_solutions, rejected_solutions)
    """
    if not solutions:
        return (
            VerificationInfo(
                verified=False,
                status="Verification unavailable",
                method="Substitution check",
                details="No discrete solutions were returned to substitute.",
            ),
            [],
            [],
        )

    diff_expr = eq.lhs - eq.rhs
    valid_sols: list[sp.Expr] = []
    rejected_sols: list[sp.Expr] = []
    symbolic_count = 0
    numeric_count = 0

    for sol in solutions:
        try:
            lhs_sub = eq.lhs.subs(var, sol)
            rhs_sub = eq.rhs.subs(var, sol)
            if any(
                val.has(sp.zoo, sp.nan, sp.oo, -sp.oo)
                for val in (lhs_sub, rhs_sub)
            ):
                rejected_sols.append(sol)
                continue

            residual = sp.simplify(diff_expr.subs(var, sol))
            if residual == 0:
                valid_sols.append(sol)
                symbolic_count += 1
            elif _is_close_complex(residual):
                valid_sols.append(sol)
                numeric_count += 1
            else:
                rejected_sols.append(sol)
        except Exception:
            rejected_sols.append(sol)

    if not valid_sols:
        return (
            VerificationInfo(
                verified=False,
                status="Verification unavailable",
                method="Substitution check",
                details="Candidate solutions failed domain or equality substitution checks.",
            ),
            valid_sols,
            rejected_sols,
        )

    if symbolic_count == len(valid_sols):
        extra = (
            f" Excluded {len(rejected_sols)} extraneous/domain-restricted value(s)."
            if rejected_sols
            else ""
        )
        return (
            VerificationInfo(
                verified=True,
                status="Symbolically verified",
                method="Exact substitution",
                details=f"Substituted {len(valid_sols)} solution(s) into the original equation and confirmed LHS - RHS = 0.{extra}",
            ),
            valid_sols,
            rejected_sols,
        )

    return (
        VerificationInfo(
            verified=True,
            status="Numerical verification",
            method="Numerical substitution",
            details=f"Substituted {len(valid_sols)} solution(s) numerically into the original equation within tolerance.",
        ),
        valid_sols,
        rejected_sols,
    )


def verify_derivative(
    original_expr: sp.Expr, derivative_expr: sp.Expr, var: sp.Symbol
) -> VerificationInfo:
    """Verify a symbolic derivative independently using central finite differences."""
    # Only run numerical finite-difference verification if expression is univariate in `var`
    free = original_expr.free_symbols | derivative_expr.free_symbols
    if not free.issubset({var}):
        return VerificationInfo(
            verified=False,
            status="Verification unavailable",
            method="Finite-difference check",
            details="Multivariate symbolic derivative computed; independent numerical check skipped for extra free symbols.",
        )

    test_points = [0.73, 1.37, 2.19, -0.85]
    h = 1e-6
    matches = 0

    for pt in test_points:
        try:
            f_plus = complex(original_expr.subs(var, pt + h).evalf(25))
            f_minus = complex(original_expr.subs(var, pt - h).evalf(25))
            fd_approx = (f_plus - f_minus) / (2 * h)
            exact_val = complex(derivative_expr.subs(var, pt).evalf(25))
            if any(abs(v) > 1e12 for v in (fd_approx, exact_val)):
                continue
            scale = max(1.0, abs(exact_val))
            if abs(fd_approx - exact_val) / scale < 1e-4:
                matches += 1
        except Exception:
            continue

    if matches >= 2:
        return VerificationInfo(
            verified=True,
            status="Numerical verification",
            method="Central finite difference",
            details=f"Confirmed derivative matches central finite differences across {matches} test points.",
        )

    return VerificationInfo(
        verified=False,
        status="Verification unavailable",
        method="Central finite difference",
        details="Could not confirm derivative numerically at sample points.",
    )


def verify_integral(
    integrand_expr: sp.Expr,
    result_expr: sp.Expr,
    var: sp.Symbol,
    is_definite: bool = False,
    lower: sp.Expr | None = None,
    upper: sp.Expr | None = None,
) -> VerificationInfo:
    """Verify indefinite integrals by differentiation, and definite integrals by numerical quadrature."""
    if result_expr.has(sp.Integral):
        return VerificationInfo(
            verified=False,
            status="Verification unavailable",
            method="Symbolic differentiation",
            details="Closed-form antiderivative could not be determined.",
        )

    if not is_definite:
        try:
            reconstructed = sp.diff(result_expr, var)
            diff_val = sp.simplify(reconstructed - integrand_expr)
            if diff_val == 0 or sp.trigsimp(diff_val) == 0:
                return VerificationInfo(
                    verified=True,
                    status="Symbolically verified",
                    method="Reverse differentiation",
                    details="Differentiated the antiderivative and confirmed it simplifies back to the integrand.",
                )
        except Exception:
            pass
        return VerificationInfo(
            verified=False,
            status="Verification unavailable",
            method="Reverse differentiation",
            details="Reverse differentiation check could not confirm equivalence symbolically.",
        )

    # Definite integral numerical quadrature check
    if lower is not None and upper is not None and integrand_expr.free_symbols.issubset({var}):
        try:
            sym_val = complex(result_expr.evalf(20))
            num_integral = sp.Integral(integrand_expr, (var, lower, upper)).evalf(15)
            num_val = complex(num_integral)
            scale = max(1.0, abs(num_val))
            if abs(sym_val - num_val) / scale < 1e-5:
                return VerificationInfo(
                    verified=True,
                    status="Numerical verification",
                    method="Numerical quadrature",
                    details="Confirmed definite integral matches high-precision numerical quadrature.",
                )
        except Exception:
            pass

    return VerificationInfo(
        verified=False,
        status="Verification unavailable",
        method="Numerical quadrature",
        details="Numerical quadrature verification was not applicable or inconclusive.",
    )


def verify_simplification(original_expr: sp.Expr, simplified_expr: sp.Expr) -> VerificationInfo:
    """Verify algebraic equivalence between original and transformed expression."""
    try:
        if sp.simplify(original_expr - simplified_expr) == 0:
            return VerificationInfo(
                verified=True,
                status="Symbolically verified",
                method="Symbolic difference",
                details="Confirmed original and simplified expressions have zero symbolic difference.",
            )
    except Exception:
        pass

    # Fallback numerical point check for univariate expressions
    free = original_expr.free_symbols | simplified_expr.free_symbols
    if not free:
        try:
            if abs(complex(original_expr.evalf(25)) - complex(simplified_expr.evalf(25))) < 1e-10:
                return VerificationInfo(
                    verified=True,
                    status="Numerical verification",
                    method="High-precision numeric check",
                    details="Confirmed exact numerical agreement to high precision.",
                )
        except Exception:
            pass

    return VerificationInfo(
        verified=False,
        status="Verification unavailable",
        method="Symbolic difference",
        details="Could not confirm equivalence independently.",
    )


def verify_matrix_inverse(matrix_a: sp.Matrix, matrix_inv: sp.Matrix) -> VerificationInfo:
    """Verify A * A^-1 == I."""
    try:
        prod = sp.simplify(matrix_a * matrix_inv)
        if prod == sp.eye(matrix_a.rows):
            return VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Matrix product identity",
                details="Verified A · A⁻¹ = I computationally.",
            )
    except Exception:
        pass
    return VerificationInfo(
        verified=False,
        status="Verification unavailable",
        method="Matrix product identity",
        details="Matrix inverse identity check could not be completed.",
    )


def verify_matrix_solve(matrix_a: sp.Matrix, vec_b: sp.Matrix, vec_x: sp.Matrix) -> VerificationInfo:
    """Verify A * x == b."""
    try:
        residual = sp.simplify(matrix_a * vec_x - vec_b)
        if residual == sp.zeros(vec_b.rows, vec_b.cols):
            return VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Matrix linear check",
                details="Verified A · x = b computationally.",
            )
    except Exception:
        pass
    return VerificationInfo(
        verified=False,
        status="Verification unavailable",
        method="Matrix linear check",
        details="Matrix solution verification failed or was inconclusive.",
    )
