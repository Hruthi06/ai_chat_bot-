"""Deterministic Logical, Analytical & Numerical Reasoning Engine.

Combines SymPy propositional logic, sequence pattern detection,
ordering/ranking constraint solving, and quantitative aptitude verification.
"""

from __future__ import annotations

import itertools
import re
from collections import defaultdict, deque
from typing import Any

import sympy as sp
from sympy.logic.boolalg import And, Equivalent, Implies, Not, Or, Xor, truth_table

from app.schemas.responses import (
    ReasoningOptionAnalysis,
    ReasoningResponse,
    SequenceCandidate,
    SequenceResponse,
    SolutionStep,
    TruthTableResponse,
    VerificationInfo,
)
from app.utils.validation import MathValidationError

REASONING_CATEGORIES = [
    "Logical Reasoning",
    "Analytical Reasoning",
    "Verbal Reasoning",
    "Numerical Reasoning",
    "Quantitative Aptitude",
    "Brain Teasers",
    "Critical Thinking",
    "Visual Reasoning",
]

_LOGIC_TOKEN_RE = re.compile(
    r"\s*(<->|<=>|->|=>|∧|∨|¬|⊕|&|\||~|!|\^|\(|\)|\b(?:AND|OR|NOT|IMPLIES|IFF|XOR|TRUE|FALSE)\b|[A-Za-z][A-Za-z0-9_]*)\s*",
    re.IGNORECASE,
)


def classify_reasoning_category(text: str, requested_category: str = "auto") -> str:
    """Classify a reasoning problem into one of the 8 supported categories."""
    if requested_category and requested_category != "auto":
        for cat in REASONING_CATEGORIES:
            if requested_category.lower() in cat.lower() or cat.lower() in requested_category.lower():
                return cat
        return requested_category

    lower = text.lower()
    if any(k in lower for k in ("truth table", "premise", "conclusion", "syllogism", "contrapositive", "converse", "tautology", "implies", "if and only if", "<->", "->")):
        return "Logical Reasoning"
    if any(k in lower for k in ("seating", "sitting", "circular", "row", "taller than", "shorter than", "older than", "younger than", "rank", "arrangement", "schedule", "adjacent", "facing north")):
        return "Analytical Reasoning"
    if any(k in lower for k in ("analogy", "odd one out", "coding", "decoding", "code language", "letter series", "synonym", "antonym")):
        return "Verbal Reasoning"
    if any(k in lower for k in ("next number", "missing number", "number series", "sequence", "pattern")):
        return "Numerical Reasoning"
    if any(k in lower for k in ("speed", "distance", "time and work", "profit", "loss", "interest", "ratio", "mixture", "average", "age", "percent", "probability", "permutation", "combination")):
        return "Quantitative Aptitude"
    if any(k in lower for k in ("fallacy", "assumption", "argument", "weakens", "strengthens", "inference", "cause and effect")):
        return "Critical Thinking"
    if any(k in lower for k in ("shape", "mirror", "rotation", "reflection", "diagram", "figure", "cube", "dice", "pattern completion")):
        return "Visual Reasoning"
    if any(k in lower for k in ("riddle", "river crossing", "truth-teller", "liar", "coin", "matchstick", "clock", "calendar", "puzzle")):
        return "Brain Teasers"
    return "Logical Reasoning"


# ============================================================================
# 1. PROPOSITIONAL LOGIC PARSER & TRUTH TABLE ENGINE (SymPy)
# ============================================================================

def _tokenize_logic(expr: str) -> list[str]:
    pos = 0
    tokens: list[str] = []
    cleaned = expr.strip()
    while pos < len(cleaned):
        m = _LOGIC_TOKEN_RE.match(cleaned, pos)
        if not m:
            raise MathValidationError(f"Unexpected character in logical expression near: '{cleaned[pos:pos+10]}'")
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


class _LogicParser:
    """Recursive-descent parser for propositional logic returning SymPy Boolean objects."""

    def __init__(self, tokens: list[str]) -> None:
        self.tokens = tokens
        self.idx = 0
        self.symbols: dict[str, sp.Symbol] = {}

    def peek(self) -> str | None:
        return self.tokens[self.idx] if self.idx < len(self.tokens) else None

    def consume(self) -> str:
        tok = self.tokens[self.idx]
        self.idx += 1
        return tok

    def _upper(self, tok: str | None) -> str | None:
        return tok.upper() if tok is not None else None

    def parse(self) -> sp.Basic:
        if not self.tokens:
            raise MathValidationError("Logical expression cannot be empty.")
        node = self.parse_iff()
        if self.idx < len(self.tokens):
            raise MathValidationError(f"Unexpected token '{self.tokens[self.idx]}' in logical expression.")
        return node

    def parse_iff(self) -> sp.Basic:
        left = self.parse_implies()
        while self._upper(self.peek()) in ("<->", "<=>", "IFF"):
            self.consume()
            right = self.parse_implies()
            left = Equivalent(left, right)
        return left

    def parse_implies(self) -> sp.Basic:
        left = self.parse_or()
        if self._upper(self.peek()) in ("->", "=>", "IMPLIES"):
            self.consume()
            right = self.parse_implies()  # right-associative
            return Implies(left, right)
        return left

    def parse_or(self) -> sp.Basic:
        left = self.parse_xor()
        while self._upper(self.peek()) in ("|", "∨", "OR"):
            self.consume()
            right = self.parse_xor()
            left = Or(left, right)
        return left

    def parse_xor(self) -> sp.Basic:
        left = self.parse_and()
        while self._upper(self.peek()) in ("^", "⊕", "XOR"):
            self.consume()
            right = self.parse_and()
            left = Xor(left, right)
        return left

    def parse_and(self) -> sp.Basic:
        left = self.parse_not()
        while self._upper(self.peek()) in ("&", "∧", "AND"):
            self.consume()
            right = self.parse_not()
            left = And(left, right)
        return left

    def parse_not(self) -> sp.Basic:
        if self._upper(self.peek()) in ("~", "¬", "!", "NOT"):
            self.consume()
            return Not(self.parse_not())
        return self.parse_atom()

    def parse_atom(self) -> sp.Basic:
        tok = self.peek()
        if tok is None:
            raise MathValidationError("Unexpected end of logical expression.")
        if tok == "(":
            self.consume()
            inner = self.parse_iff()
            if self.peek() != ")":
                raise MathValidationError("Unbalanced parentheses in logical expression.")
            self.consume()
            return inner
        up = tok.upper()
        if up in ("AND", "OR", "IMPLIES", "IFF", "XOR", "->", "<->", "<=>", "=>", "&", "|", ")"):
            raise MathValidationError(f"Expected a proposition variable, got '{tok}'.")
        self.consume()
        if up == "TRUE":
            return sp.true
        if up == "FALSE":
            return sp.false
        if tok not in self.symbols:
            self.symbols[tok] = sp.Symbol(tok)
        return self.symbols[tok]


def parse_logic_expression(raw: str) -> tuple[sp.Basic, list[sp.Symbol]]:
    tokens = _tokenize_logic(raw)
    parser = _LogicParser(tokens)
    expr = parser.parse()
    vars_sorted = sorted(parser.symbols.values(), key=lambda s: s.name)
    if len(vars_sorted) > 6:
        raise MathValidationError("Truth tables support at most 6 proposition variables at once.")
    return expr, vars_sorted


def analyze_truth_table(
    expression: str,
    compare_expression: str | None = None,
    premises: list[str] | None = None,
    conclusion: str | None = None,
) -> TruthTableResponse:
    """Compute a complete truth table, equivalence, entailment, and conditional forms."""
    expr, expr_vars = parse_logic_expression(expression)

    all_vars_map: dict[str, sp.Symbol] = {v.name: v for v in expr_vars}
    cmp_expr = None
    if compare_expression and compare_expression.strip():
        cmp_expr, cmp_vars = parse_logic_expression(compare_expression)
        for v in cmp_vars:
            all_vars_map[v.name] = v

    prem_exprs: list[sp.Basic] = []
    conc_expr = None
    if premises and conclusion and conclusion.strip():
        for p in premises:
            if p.strip():
                pe, pv = parse_logic_expression(p)
                prem_exprs.append(pe)
                for v in pv:
                    all_vars_map[v.name] = v
        conc_expr, cv = parse_logic_expression(conclusion)
        for v in cv:
            all_vars_map[v.name] = v

    ordered_vars = sorted(all_vars_map.values(), key=lambda s: s.name)
    if len(ordered_vars) > 6:
        raise MathValidationError("Combined truth table exceeds 6 variables.")

    rows: list[list[bool]] = []
    outputs: list[bool] = []
    headers = [v.name for v in ordered_vars] + [expression]
    if cmp_expr is not None:
        headers.append(compare_expression.strip())  # type: ignore[union-attr]

    eq_matches = True
    if ordered_vars:
        for assignment in itertools.product([True, False], repeat=len(ordered_vars)):
            subs_map = dict(zip(ordered_vars, assignment))
            val = bool(expr.subs(subs_map))
            outputs.append(val)
            row = list(assignment) + [val]
            if cmp_expr is not None:
                cval = bool(cmp_expr.subs(subs_map))
                row.append(cval)
                if cval != val:
                    eq_matches = False
            rows.append(row)
    else:
        val = bool(expr)
        outputs.append(val)
        row = [val]
        if cmp_expr is not None:
            cval = bool(cmp_expr)
            row.append(cval)
            eq_matches = cval == val
        rows.append(row)

    if all(outputs):
        classification = "Tautology"
    elif not any(outputs):
        classification = "Contradiction"
    else:
        classification = "Contingency"

    entailment_valid: bool | None = None
    if prem_exprs and conc_expr is not None:
        combined_prem = And(*prem_exprs) if len(prem_exprs) > 1 else prem_exprs[0]
        entail_expr = Implies(combined_prem, conc_expr)
        entailment_valid = all(
            bool(entail_expr.subs(dict(zip(ordered_vars, a))))
            for a in itertools.product([True, False], repeat=len(ordered_vars))
        ) if ordered_vars else bool(entail_expr)

    contrapositive = converse = inverse = None
    if isinstance(expr, Implies):
        p_node, q_node = expr.args
        contrapositive = f"~({q_node}) -> ~({p_node})"
        converse = f"{q_node} -> {p_node}"
        inverse = f"~({p_node}) -> ~({q_node})"

    return TruthTableResponse(
        expression=expression,
        variables=[v.name for v in ordered_vars],
        headers=headers,
        rows=rows,
        classification=classification,  # type: ignore[arg-type]
        equivalent_to_comparison=eq_matches if cmp_expr is not None else None,
        entailment_valid=entailment_valid,
        contrapositive=contrapositive,
        converse=converse,
        inverse=inverse,
        verification=VerificationInfo(
            verified=True,
            status="Verified computationally",
            method="Exhaustive truth-table evaluation",
            details=f"Evaluated all {len(rows)} truth assignment(s) using SymPy boolean logic.",
        ),
    )


# ============================================================================
# 2. NUMBER SEQUENCE & PATTERN ANALYZER
# ============================================================================

def _parse_sequence_numbers(raw: str) -> list[sp.Rational]:
    tokens = re.findall(r"[-+]?\d+(?:\.\d+)?(?:/\d+)?", raw)
    if len(tokens) < 3:
        raise MathValidationError("Please enter at least 3 numbers separated by commas to analyze a sequence.")
    if len(tokens) > 25:
        raise MathValidationError("Sequence length exceeds maximum of 25 terms.")
    return [sp.Rational(t) for t in tokens]


def _fmt_rat(r: sp.Rational) -> str:
    if r.q == 1:
        return str(r.p)
    val = float(r)
    if abs(val - round(val)) < 1e-12:
        return str(int(round(val)))
    return f"{val:g}"


def analyze_number_sequence(raw_terms: str) -> SequenceResponse:
    """Identify candidate mathematical rules that match all provided sequence terms."""
    terms = _parse_sequence_numbers(raw_terms)
    n_terms = len(terms)
    candidates: list[SequenceCandidate] = []

    # 1. Arithmetic progression (constant 1st difference)
    diffs1 = [terms[i + 1] - terms[i] for i in range(n_terms - 1)]
    if len(set(diffs1)) == 1:
        d = diffs1[0]
        next_vals = [terms[-1] + d * k for k in (1, 2, 3)]
        candidates.append(
            SequenceCandidate(
                rule_name="Arithmetic Progression",
                rule_description=f"Constant difference of {_fmt_rat(d)} between consecutive terms.",
                next_terms=[_fmt_rat(v) for v in next_vals],
                formula=f"a_n = {_fmt_rat(terms[0])} + (n - 1)·({_fmt_rat(d)})",
            )
        )

    # 2. Geometric progression (constant ratio)
    if all(t != 0 for t in terms[:-1]):
        ratios = [terms[i + 1] / terms[i] for i in range(n_terms - 1)]
        if len(set(ratios)) == 1 and ratios[0] != 1:
            r = ratios[0]
            next_vals = [terms[-1] * (r**k) for k in (1, 2, 3)]
            candidates.append(
                SequenceCandidate(
                    rule_name="Geometric Progression",
                    rule_description=f"Each term is multiplied by constant ratio {_fmt_rat(r)}.",
                    next_terms=[_fmt_rat(v) for v in next_vals],
                    formula=f"a_n = {_fmt_rat(terms[0])} · ({_fmt_rat(r)})^(n - 1)",
                )
            )

    # 3. Quadratic / 2nd-order constant differences (e.g., 2, 6, 12, 20, 30)
    if n_terms >= 4 and len(set(diffs1)) > 1:
        diffs2 = [diffs1[i + 1] - diffs1[i] for i in range(len(diffs1) - 1)]
        if len(set(diffs2)) == 1:
            d2 = diffs2[0]
            last_t = terms[-1]
            last_d = diffs1[-1]
            next_vals = []
            for _ in range(3):
                last_d = last_d + d2
                last_t = last_t + last_d
                next_vals.append(last_t)
            candidates.append(
                SequenceCandidate(
                    rule_name="Quadratic / Second-Difference Pattern",
                    rule_description=f"First differences increase by a constant {_fmt_rat(d2)} at each step.",
                    next_terms=[_fmt_rat(v) for v in next_vals],
                    formula=f"Δ²a_n = {_fmt_rat(d2)}",
                )
            )

    # 4. Cubic / 3rd-order constant differences
    if n_terms >= 5:
        diffs2 = [diffs1[i + 1] - diffs1[i] for i in range(len(diffs1) - 1)]
        diffs3 = [diffs2[i + 1] - diffs2[i] for i in range(len(diffs2) - 1)]
        if len(set(diffs2)) > 1 and len(set(diffs3)) == 1:
            d3 = diffs3[0]
            last_t = terms[-1]
            last_d1 = diffs1[-1]
            last_d2 = diffs2[-1]
            next_vals = []
            for _ in range(3):
                last_d2 += d3
                last_d1 += last_d2
                last_t += last_d1
                next_vals.append(last_t)
            candidates.append(
                SequenceCandidate(
                    rule_name="Cubic / Third-Difference Pattern",
                    rule_description=f"Third differences equal constant {_fmt_rat(d3)}.",
                    next_terms=[_fmt_rat(v) for v in next_vals],
                )
            )

    # 5. Fibonacci-like additive recurrence: a_n = a_{n-1} + a_{n-2}
    if n_terms >= 4 and all(terms[i] == terms[i - 1] + terms[i - 2] for i in range(2, n_terms)):
        a, b = terms[-2], terms[-1]
        next_vals = []
        for _ in range(3):
            a, b = b, a + b
            next_vals.append(b)
        candidates.append(
            SequenceCandidate(
                rule_name="Fibonacci-Style Additive Recurrence",
                rule_description="Each term equals the sum of the two preceding terms.",
                next_terms=[_fmt_rat(v) for v in next_vals],
                formula="a_n = a_{n-1} + a_{n-2}",
            )
        )

    # 6. Power / Squares + offset: a_n = n^2 + c (1-indexed)
    sq_offsets = [terms[i] - (i + 1) ** 2 for i in range(n_terms)]
    if len(set(sq_offsets)) == 1 and not any(c.rule_name.startswith("Quadratic") for c in candidates):
        c = sq_offsets[0]
        next_vals = [sp.Rational((n_terms + k) ** 2) + c for k in (1, 2, 3)]
        candidates.append(
            SequenceCandidate(
                rule_name="Shifted Squares Pattern",
                rule_description=f"Each term equals n² + ({_fmt_rat(c)}).",
                next_terms=[_fmt_rat(v) for v in next_vals],
                formula=f"a_n = n^2 + ({_fmt_rat(c)})",
            )
        )

    # 7. Alternating arithmetic subsequences (when >= 6 terms)
    if n_terms >= 6 and not candidates:
        evens = terms[0::2]
        odds = terms[1::2]
        even_d = {evens[i + 1] - evens[i] for i in range(len(evens) - 1)}
        odd_d = {odds[i + 1] - odds[i] for i in range(len(odds) - 1)}
        if len(even_d) == 1 and len(odd_d) == 1:
            de = next(iter(even_d))
            do = next(iter(odd_d))
            next_vals = []
            idx = n_terms
            last_e, last_o = evens[-1], odds[-1]
            for _ in range(3):
                if idx % 2 == 0:
                    last_e += de
                    next_vals.append(last_e)
                else:
                    last_o += do
                    next_vals.append(last_o)
                idx += 1
            candidates.append(
                SequenceCandidate(
                    rule_name="Alternating Two-Subsequence Pattern",
                    rule_description=f"Odd-position terms change by {_fmt_rat(de)}, even-position terms change by {_fmt_rat(do)}.",
                    next_terms=[_fmt_rat(v) for v in next_vals],
                )
            )

    # 8. Linear recurrence a_n = m * a_{n-1} + c
    if n_terms >= 4 and not candidates and terms[1] != terms[0]:
        m = (terms[2] - terms[1]) / (terms[1] - terms[0])
        c = terms[1] - m * terms[0]
        if all(terms[i] == m * terms[i - 1] + c for i in range(1, n_terms)):
            curr = terms[-1]
            next_vals = []
            for _ in range(3):
                curr = m * curr + c
                next_vals.append(curr)
            candidates.append(
                SequenceCandidate(
                    rule_name="Affine Recurrence",
                    rule_description=f"Each term follows a_n = ({_fmt_rat(m)})·a_{{n-1}} + ({_fmt_rat(c)}).",
                    next_terms=[_fmt_rat(v) for v in next_vals],
                    formula=f"a_n = ({_fmt_rat(m)})a_{{n-1}} + ({_fmt_rat(c)})",
                )
            )

    distinct_next = {tuple(c.next_terms) for c in candidates}
    is_ambiguous = len(distinct_next) > 1

    if candidates:
        verif = VerificationInfo(
            verified=True,
            status="Verified computationally",
            method="All-term rule validation",
            details=(
                f"Validated {len(candidates)} candidate rule(s) against all {n_terms} input terms."
                + (" Multiple rules fit; flagged as potentially ambiguous." if is_ambiguous else "")
            ),
        )
    else:
        verif = VerificationInfo(
            verified=False,
            status="Verification unavailable",
            method="All-term rule validation",
            details="No standard closed-form sequence rule matched all provided terms.",
        )

    return SequenceResponse(
        input_terms=[_fmt_rat(t) for t in terms],
        is_ambiguous=is_ambiguous,
        candidates=candidates,
        verification=verif,
    )


# ============================================================================
# 3. COMPARISON / RANKING CONSTRAINT SOLVER
# ============================================================================

_COMPARISON_VERBS = {
    "taller": ("tallest", "shortest", True),
    "higher": ("highest", "lowest", True),
    "older": ("oldest", "youngest", True),
    "heavier": ("heaviest", "lightest", True),
    "faster": ("fastest", "slowest", True),
    "richer": ("richest", "poorest", True),
    "larger": ("largest", "smallest", True),
    "greater": ("greatest", "smallest", True),
    "more": ("most", "least", True),
    "shorter": ("tallest", "shortest", False),
    "younger": ("oldest", "youngest", False),
    "lighter": ("heaviest", "lightest", False),
    "slower": ("fastest", "slowest", False),
    "smaller": ("largest", "smallest", False),
    "less": ("most", "least", False),
    "lower": ("highest", "lowest", False),
}


def try_solve_ordering_puzzle(question: str) -> dict[str, Any] | None:
    """Detect and deterministically solve transitive ordering/ranking puzzles."""
    pattern = re.compile(
        r"\b([A-Za-z][A-Za-z0-9_]*)\s+is\s+(taller|shorter|higher|lower|older|younger|heavier|lighter|faster|slower|richer|larger|smaller|greater|more|less)\s+than\s+([A-Za-z][A-Za-z0-9_]*)",
        re.IGNORECASE,
    )
    matches = pattern.findall(question)
    if len(matches) < 2:
        return None

    edges: list[tuple[str, str, str]] = []
    nodes: set[str] = set()
    high_label = "highest"
    low_label = "lowest"

    for subj, adj, obj in matches:
        adj_l = adj.lower()
        hi_lbl, lo_lbl, is_gt = _COMPARISON_VERBS[adj_l]
        high_label, low_label = hi_lbl, lo_lbl
        if is_gt:
            edges.append((subj, obj, f"{subj} > {obj} ({subj} is {adj_l} than {obj})"))
        else:
            edges.append((obj, subj, f"{obj} > {subj} ({subj} is {adj_l} than {obj})"))
        nodes.add(subj)
        nodes.add(obj)

    # Topological sort + cycle check
    adj_map: dict[str, set[str]] = defaultdict(set)
    indegree: dict[str, int] = {n: 0 for n in nodes}
    for hi, lo, _ in edges:
        if lo not in adj_map[hi]:
            adj_map[hi].add(lo)
            indegree[lo] += 1

    queue = deque([n for n, deg in indegree.items() if deg == 0])
    topo: list[str] = []
    ambiguous_order = len(queue) > 1
    while queue:
        if len(queue) > 1:
            ambiguous_order = True
        curr = queue.popleft()
        topo.append(curr)
        for nxt in adj_map[curr]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if len(topo) != len(nodes):
        return {
            "consistent": False,
            "error": "Logical contradiction detected in ordering constraints (cyclic relationships).",
            "edges": [e[2] for e in edges],
        }

    # Verify every constraint against topological order
    pos = {name: i for i, name in enumerate(topo)}
    all_satisfied = all(pos[hi] < pos[lo] for hi, lo, _ in edges)

    # Check if asking for top or bottom
    lower_q = question.lower()
    asked_lowest = any(w in lower_q for w in ("shortest", "youngest", "lightest", "slowest", "smallest", "lowest", "least"))
    asked_highest = any(w in lower_q for w in ("tallest", "oldest", "heaviest", "fastest", "largest", "highest", "greatest", "most"))

    top_candidates = [n for n in nodes if all(n not in adj_map[other] for other in nodes)]
    bottom_candidates = [n for n in nodes if not adj_map[n]]

    if asked_lowest and len(bottom_candidates) == 1:
        target_ans = f"{bottom_candidates[0]} is the {low_label}."
    elif asked_highest and len(top_candidates) == 1:
        target_ans = f"{top_candidates[0]} is the {high_label}."
    elif not ambiguous_order:
        target_ans = " > ".join(topo)
    else:
        target_ans = (
            f"Possible top: {', '.join(sorted(top_candidates))}; "
            f"Possible bottom: {', '.join(sorted(bottom_candidates))} (ordering has ties/unconstrained pairs)."
        )

    return {
        "consistent": True,
        "all_satisfied": all_satisfied,
        "ordering": topo,
        "ambiguous": ambiguous_order,
        "edges": [e[2] for e in edges],
        "answer": target_ans,
        "top_candidates": top_candidates,
        "bottom_candidates": bottom_candidates,
    }


def analyze_reasoning_deterministic(question: str, category: str = "auto") -> dict[str, Any]:
    """Run all safe deterministic reasoning analyzers applicable to the question."""
    detected_cat = classify_reasoning_category(question, category)
    findings: dict[str, Any] = {"category": detected_cat}

    # 1. Ordering / ranking constraints
    order_res = try_solve_ordering_puzzle(question)
    if order_res is not None:
        findings["ordering_puzzle"] = order_res

    # 2. Sequence detection when numbers are comma/space separated in sequence context
    if detected_cat == "Numerical Reasoning" or any(
        kw in question.lower() for kw in ("next number", "missing number", "series", "sequence")
    ):
        nums = re.findall(r"[-+]?\d+(?:\.\d+)?", question)
        if 3 <= len(nums) <= 15:
            try:
                seq_res = analyze_number_sequence(", ".join(nums))
                if seq_res.candidates:
                    findings["sequence_analysis"] = seq_res.model_dump()
            except Exception:
                pass

    # 3. Direct propositional logic if user wrote symbolic operators
    if any(op in question for op in ("->", "<->", "&", "|", "~")):
        # Try extracting single line symbolic formula
        m = re.search(r"([A-Za-z~!(][A-Za-z0-9_ \t&|~^()<>\-!=]{2,120})", question)
        if m:
            candidate = m.group(1).strip()
            try:
                tt = analyze_truth_table(candidate)
                findings["truth_table"] = tt.model_dump()
            except Exception:
                pass

    return findings


def build_offline_reasoning_response(
    question: str,
    category: str,
    options: list[str],
    ai_notice: str,
) -> ReasoningResponse:
    """Return an honest deterministic response if AI is unavailable, or clear configuration message."""
    findings = analyze_reasoning_deterministic(question, category)
    resolved_cat = findings["category"]

    if "ordering_puzzle" in findings:
        ord_data = findings["ordering_puzzle"]
        if not ord_data["consistent"]:
            return ReasoningResponse(
                question=question,
                category=resolved_cat,
                rules_or_conditions=ord_data["edges"],
                steps=[
                    SolutionStep(
                        step_number=1,
                        title="Check logical consistency",
                        explanation=ord_data["error"],
                    )
                ],
                answer="Contradiction — no consistent ordering exists",
                explanation=ord_data["error"],
                verification=VerificationInfo(
                    verified=True,
                    status="Verified computationally",
                    method="Directed-graph cycle detection",
                    details="Detected a cycle across the stated comparison constraints.",
                ),
                ai_used=False,
                ai_notice=ai_notice,
                deterministic_result=ord_data,
            )

        steps = [
            SolutionStep(
                step_number=i + 1,
                title=f"Constraint {i + 1}",
                explanation=edge,
            )
            for i, edge in enumerate(ord_data["edges"])
        ]
        if not ord_data["ambiguous"]:
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    title="Combine relationships",
                    explanation=f"Combining all transitive constraints yields: {' > '.join(ord_data['ordering'])}.",
                )
            )
        return ReasoningResponse(
            question=question,
            category=resolved_cat,
            relevant_information=ord_data["ordering"],
            rules_or_conditions=ord_data["edges"],
            steps=steps,
            answer=ord_data["answer"],
            explanation=f"Solved deterministically via topological constraint satisfaction. {ord_data['answer']}",
            verification=VerificationInfo(
                verified=bool(ord_data["all_satisfied"]),
                status="Verified computationally" if ord_data["all_satisfied"] else "Verification unavailable",
                method="Constraint satisfaction check",
                details="Checked every stated comparison against the derived ordering.",
            ),
            ai_used=False,
            ai_notice=ai_notice,
            deterministic_result=ord_data,
        )

    if "sequence_analysis" in findings:
        seq = findings["sequence_analysis"]
        first = seq["candidates"][0]
        steps = [
            SolutionStep(
                step_number=i + 1,
                title=cand["rule_name"],
                explanation=f"{cand['rule_description']} Next terms: {', '.join(cand['next_terms'])}",
                expression_latex=cand.get("formula"),
            )
            for i, cand in enumerate(seq["candidates"])
        ]
        ambiguity_note = (
            " Note: Multiple mathematical rules match the given terms, so the continuation may be ambiguous."
            if seq["is_ambiguous"]
            else ""
        )
        return ReasoningResponse(
            question=question,
            category=resolved_cat,
            relevant_information=seq["input_terms"],
            steps=steps,
            answer=f"Next term: {first['next_terms'][0]} (Rule: {first['rule_name']})",
            explanation=f"{first['rule_description']}{ambiguity_note}",
            verification=VerificationInfo(**seq["verification"]),
            ai_used=False,
            ai_notice=ai_notice,
            deterministic_result=seq,
        )

    if "truth_table" in findings:
        tt = findings["truth_table"]
        return ReasoningResponse(
            question=question,
            category="Logical Reasoning",
            relevant_information=[f"Variables: {', '.join(tt['variables'])}"],
            steps=[
                SolutionStep(
                    step_number=1,
                    title="Evaluate truth table",
                    explanation=f"Evaluated {len(tt['rows'])} truth assignments. Classification: {tt['classification']}.",
                )
            ],
            answer=f"{tt['classification']} ({len(tt['rows'])} rows evaluated)",
            explanation=f"The logical formula `{tt['expression']}` is a {tt['classification']}.",
            verification=VerificationInfo(**tt["verification"]),
            ai_used=False,
            ai_notice=ai_notice,
            deterministic_result=tt,
        )

    return ReasoningResponse(
        question=question,
        category=resolved_cat,
        steps=[],
        answer="AI configuration required for open-ended reasoning",
        explanation=ai_notice,
        verification=VerificationInfo(verified=False, status="Verification unavailable"),
        ai_used=False,
        ai_notice=ai_notice,
    )
