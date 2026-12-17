"""Knowledge-Base & IF-THEN Rule-Based Reasoning Engine.

Supports:
- Searching a structured knowledge base for simple user questions.
- Parsing and applying IF-THEN rules (Forward Chaining & Modus Tollens).
- Remembering facts and rules from previous turns in the session history.
- Automatically deriving conclusions with step-by-step reasoning explanations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.requests import ChatHistoryItem
from app.schemas.responses import ChatResponse, SolutionStep, VerificationInfo


@dataclass(frozen=True)
class Rule:
    id: str
    conditions: tuple[str, ...]
    conclusion: str
    description: str
    source: str = "Knowledge Base"


# Built-in Knowledge Base: Concepts & Everyday/Logical Rules
KNOWLEDGE_BASE_CONCEPTS: list[dict[str, str | list[str]]] = [
    {
        "title": "Modus Ponens (IF-THEN Rule)",
        "keywords": ["modus ponens", "if then", "if-then", "conditional rule", "implication"],
        "summary": "Modus Ponens states that if 'IF P THEN Q' is true and P is true, then Q must be true.",
        "example": "Rule: IF it rains THEN the ground gets wet. Fact: It rains. Conclusion: The ground gets wet.",
    },
    {
        "title": "Modus Tollens",
        "keywords": ["modus tollens", "contrapositive", "not q", "denying consequent"],
        "summary": "Modus Tollens states that if 'IF P THEN Q' is true and Q is false (NOT Q), then P must be false (NOT P).",
        "example": "Rule: IF it rains THEN the ground gets wet. Fact: The ground is NOT wet. Conclusion: It did NOT rain.",
    },
    {
        "title": "Forward Chaining",
        "keywords": ["forward chaining", "derive conclusion", "rule engine", "inference engine"],
        "summary": "Forward chaining starts from known facts, checks which IF-THEN rules have their conditions satisfied, and repeatedly derives new conclusions until no more rules apply.",
        "example": "Facts: A is true. Rules: IF A THEN B; IF B THEN C. Derived: B, then C.",
    },
    {
        "title": "Deductive vs Inductive Reasoning",
        "keywords": ["deductive", "inductive", "difference between deductive and inductive"],
        "summary": "Deductive reasoning derives guaranteed conclusions from general rules and premises. Inductive reasoning infers probable general patterns from specific observations.",
        "example": "Deductive: All mammals are warm-blooded; whales are mammals -> whales are warm-blooded.",
    },
    {
        "title": "Syllogism",
        "keywords": ["syllogism", "all a are b", "premise", "major premise"],
        "summary": "A syllogism is a deductive argument where a conclusion is inferred from two premises (e.g., All A are B, and X is A, therefore X is B).",
        "example": "All humans are mortal. Socrates is a human. Therefore, Socrates is mortal.",
    },
    {
        "title": "Knowledge Base",
        "keywords": ["knowledge base", "kb", "fact store", "what is a knowledge base"],
        "summary": "A knowledge base is a structured collection of verified facts, concepts, and IF-THEN rules that an AI reasoning system searches and combines to answer questions.",
        "example": "Storing domain rules like 'IF temperature >= 100C THEN water boils'.",
    },
    {
        "title": "Water Cycle & Boiling Point",
        "keywords": ["boiling point", "water boils", "freezing point", "ice melts", "100"],
        "summary": "At standard atmospheric pressure (1 atm), water freezes at 0°C (32°F) and boils at 100°C (212°F).",
        "example": "IF temperature >= 100°C THEN water boils.",
    },
    {
        "title": "Pythagorean Theorem",
        "keywords": ["pythagorean", "right triangle", "hypotenuse"],
        "summary": "In any right-angled triangle, the square of the hypotenuse c equals the sum of squares of the other two sides: a² + b² = c².",
        "example": "For sides 3 and 4, c = √(3² + 4²) = 5.",
    },
    {
        "title": "Derivatives (Calculus)",
        "keywords": ["derivative", "derivatives", "differentiation", "rate of change", "slope"],
        "summary": "A derivative measures how fast a function changes as its input changes (the instantaneous rate of change or slope of the tangent line).",
        "example": "For f(x) = x², the derivative is f'(x) = 2x.",
    },
    {
        "title": "Integrals (Calculus)",
        "keywords": ["integral", "integrals", "integration", "antiderivative", "area under curve"],
        "summary": "An integral computes the accumulated quantity or signed area under a curve, and is the reverse operation of differentiation.",
        "example": "∫ 2x dx = x² + C.",
    },
]

BUILTIN_RULES: list[Rule] = [
    Rule(
        id="KB-R1",
        conditions=("it rains",),
        conclusion="the ground gets wet",
        description="IF it rains THEN the ground gets wet",
    ),
    Rule(
        id="KB-R2",
        conditions=("the ground gets wet",),
        conclusion="the road is slippery",
        description="IF the ground gets wet THEN the road is slippery",
    ),
    Rule(
        id="KB-R3",
        conditions=("temperature is 100c or higher",),
        conclusion="water boils",
        description="IF temperature is 100°C or higher THEN water boils",
    ),
    Rule(
        id="KB-R4",
        conditions=("temperature is 0c or lower",),
        conclusion="water freezes",
        description="IF temperature is 0°C or lower THEN water freezes",
    ),
    Rule(
        id="KB-R5",
        conditions=("battery is 0%",),
        conclusion="the device turns off",
        description="IF battery is 0% THEN the device turns off",
    ),
    Rule(
        id="KB-R6",
        conditions=("the traffic light is red",),
        conclusion="vehicles must stop",
        description="IF the traffic light is red THEN vehicles must stop",
    ),
]


def _normalize_clause(text: str) -> str:
    cleaned = text.strip().lower()
    cleaned = re.sub(r"^(?:that|the fact that)\s+", "", cleaned)
    cleaned = re.sub(r"[.?!,;]+$", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    # Normalize common phrasing variants
    cleaned = cleaned.replace("it is raining", "it rains")
    cleaned = cleaned.replace("the ground is wet", "the ground gets wet")
    return cleaned.strip()


def _negate_clause(clause: str) -> str:
    c = _normalize_clause(clause)
    if c.startswith("not "):
        return c[4:].strip()
    return f"not {c}"


def _extract_negation(clause: str) -> str | None:
    """If clause expresses negation ('it does not rain', 'not X', 'X is not Y'), return positive form."""
    c = _normalize_clause(clause)
    if c.startswith("not "):
        return c[4:].strip()
    m = re.match(r"^(.+?)\s+(?:does not|do not|did not|is not|are not|cannot|can't|won't|will not)\s+(.+)$", c)
    if m:
        subj, rest = m.group(1).strip(), m.group(2).strip()
        # Handle "it does not rain" -> "it rains" / "the ground is not wet" -> "the ground gets wet"
        if subj == "it" and rest == "rain":
            return "it rains"
        if subj == "the ground" and rest == "wet":
            return "the ground gets wet"
        return _normalize_clause(f"{subj} {rest}")
    return None


def _extract_rules_and_facts_from_text(text: str, source_label: str) -> tuple[list[Rule], list[str], list[str]]:
    """Parse IF-THEN rules, universal 'All A are B' rules, and factual statements from text."""
    rules: list[Rule] = []
    facts: list[str] = []
    negated_facts: list[str] = []

    # Split into sentences/clauses by '.', ';', '\n'
    segments = [s.strip() for s in re.split(r"[.\n;]+", text) if s.strip()]

    for idx, seg in enumerate(segments):
        # Skip pure questions
        if seg.endswith("?") and not re.search(r"\bif\b", seg, re.IGNORECASE):
            continue

        # 1. Explicit IF ... THEN ... (or IF ..., ...)
        if_then = re.match(
            r"^(?:suppose\s+|given\s+)?if\s+(.+?)(?:,\s*then\s+|\s+then\s+|,\s+)(.+)$",
            seg,
            flags=re.IGNORECASE,
        )
        if if_then:
            cond_raw = if_then.group(1).strip()
            conc_raw = if_then.group(2).strip()
            # Support AND conditions: "IF A and B THEN C"
            conds = tuple(
                _normalize_clause(c)
                for c in re.split(r"\s+\band\b\s+", cond_raw, flags=re.IGNORECASE)
                if c.strip()
            )
            conc = _normalize_clause(conc_raw)
            if conds and conc:
                rules.append(
                    Rule(
                        id=f"{source_label}-R{idx+1}",
                        conditions=conds,
                        conclusion=conc,
                        description=f"IF {' AND '.join(conds)} THEN {conc}",
                        source=source_label,
                    )
                )
            continue

        # 2. Universal syllogism: "All <A> are <B>" -> IF X is <A> THEN X is <B>
        all_are = re.match(r"^all\s+([a-zA-Z0-9_ ]+?)\s+are\s+([a-zA-Z0-9_ ]+)$", seg, flags=re.IGNORECASE)
        if all_are:
            cat_a = _normalize_clause(all_are.group(1))
            cat_b = _normalize_clause(all_are.group(2))
            rules.append(
                Rule(
                    id=f"{source_label}-SYL{idx+1}",
                    conditions=(f"__category__:{cat_a}",),
                    conclusion=f"__category__:{cat_b}",
                    description=f"All {cat_a} are {cat_b}",
                    source=source_label,
                )
            )
            continue

        # 3. Fact statements ("Remember that ...", "Given that ...", "X is true", or declarative clause)
        fact_text = re.sub(
            r"^(?:remember\s+(?:that\s+)?|note\s+(?:that\s+)?|given\s+(?:that\s+)?|suppose\s+(?:that\s+)?|fact:\s*)",
            "",
            seg,
            flags=re.IGNORECASE,
        ).strip()

        # Skip meta questions or pure arithmetic expressions (e.g. "6+7")
        if re.match(r"^(?:what|why|how|who|when|where|which|can you|do you|did|is|are)\b", fact_text, re.IGNORECASE):
            continue
        if re.fullmatch(r"[0-9+\-*/^().%\s√πe=<>]+", fact_text):
            continue

        neg = _extract_negation(fact_text)
        if neg:
            negated_facts.append(neg)
            facts.append(_negate_clause(neg))
        else:
            norm = _normalize_clause(fact_text)
            if norm:
                facts.append(norm)

    return rules, facts, negated_facts


def _search_knowledge_base(query: str) -> list[dict[str, str | list[str]]]:
    """Search built-in Knowledge Base concepts only for explicit conceptual/lookup questions."""
    q_lower = query.strip().lower()
    # Do not treat custom IF-THEN scenarios as a request for a KB definition
    if re.search(r"\bif\b.+\bthen\b", q_lower):
        return []
    is_lookup = bool(
        re.match(r"^(?:what|explain|define|tell me|how does|search|describe)\b", q_lower)
        or "difference between" in q_lower
    )
    if not is_lookup:
        return []

    q_words = set(re.findall(r"[a-z0-9]+", q_lower))
    scored: list[tuple[int, dict[str, str | list[str]]]] = []

    for entry in KNOWLEDGE_BASE_CONCEPTS:
        score = 0
        for kw in entry["keywords"]:
            if kw in q_lower:
                score += 5
        title_words = set(re.findall(r"[a-z0-9]+", str(entry["title"]).lower()))
        score += len(q_words & title_words) * 2
        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [pair[1] for pair in scored[:3]]


def _run_forward_chaining(
    initial_facts: list[str],
    negated_facts: list[str],
    rules: list[Rule],
) -> tuple[list[str], list[dict[str, str]]]:
    """Apply IF-THEN rules, syllogisms, and Modus Tollens until fixpoint."""
    known = set(initial_facts)
    neg_known = set(negated_facts)
    derivations: list[dict[str, str]] = []
    fired_keys: set[str] = set()

    # Track entity -> categories for syllogisms ("Socrates is a human")
    entity_cats: dict[str, set[str]] = {}
    for fact in list(known):
        m = re.match(r"^(.+?)\s+is\s+(?:a|an)\s+(.+)$", fact)
        if m:
            ent = m.group(1).strip()
            cat = m.group(2).strip()
            # Handle singular/plural match ("human" vs "humans")
            entity_cats.setdefault(ent, set()).update({cat, f"{cat}s", cat.rstrip("s")})

    changed = True
    iterations = 0
    while changed and iterations < 25:
        changed = False
        iterations += 1

        for rule in rules:
            # Syllogism rule: __category__:A -> __category__:B
            if len(rule.conditions) == 1 and rule.conditions[0].startswith("__category__:"):
                cat_a = rule.conditions[0].split(":", 1)[1]
                cat_b = rule.conclusion.split(":", 1)[1]
                cat_a_variants = {cat_a, cat_a.rstrip("s"), f"{cat_a}s"}
                for ent, cats in list(entity_cats.items()):
                    if cats & cat_a_variants:
                        derived_fact = f"{ent} is {cat_b.rstrip('s') if not cat_b.endswith('ss') else cat_b}"
                        key = f"{rule.id}:{ent}"
                        if key not in fired_keys:
                            fired_keys.add(key)
                            known.add(derived_fact)
                            entity_cats[ent].update({cat_b, cat_b.rstrip("s")})
                            derivations.append(
                                {
                                    "rule": rule.description,
                                    "source": rule.source,
                                    "matched": f"{ent} belongs to {cat_a}",
                                    "derived": derived_fact,
                                }
                            )
                            changed = True
                continue

            # Standard Modus Ponens: all conditions in known
            if all(c in known for c in rule.conditions):
                key = f"MP:{rule.id}:{rule.conclusion}"
                if key not in fired_keys and rule.conclusion not in known:
                    fired_keys.add(key)
                    known.add(rule.conclusion)
                    derivations.append(
                        {
                            "rule": rule.description,
                            "source": rule.source,
                            "matched": " AND ".join(rule.conditions),
                            "derived": rule.conclusion,
                        }
                    )
                    changed = True

            # Modus Tollens (single-condition rules): NOT conclusion -> NOT condition
            if len(rule.conditions) == 1 and rule.conclusion in neg_known:
                cond = rule.conditions[0]
                neg_cond = _negate_clause(cond)
                key = f"MT:{rule.id}:{neg_cond}"
                if key not in fired_keys and neg_cond not in known:
                    fired_keys.add(key)
                    known.add(neg_cond)
                    neg_known.add(cond)
                    derivations.append(
                        {
                            "rule": f"{rule.description} (Modus Tollens)",
                            "source": rule.source,
                            "matched": f"NOT ({rule.conclusion})",
                            "derived": neg_cond,
                        }
                    )
                    changed = True

    return sorted(known - set(initial_facts)), derivations


def reason_with_knowledge_base(
    message: str,
    history: list[ChatHistoryItem],
) -> dict | None:
    """Analyze the current message + session history using KB search and IF-THEN rule inference.

    Returns a structured dict if KB concepts, session memory, or IF-THEN derivations apply.
    """
    session_rules: list[Rule] = []
    session_facts: list[str] = []
    session_neg_facts: list[str] = []

    # 1. Remember facts and rules from previous user messages in this session
    for idx, item in enumerate(history):
        if item.role == "user":
            r, f, nf = _extract_rules_and_facts_from_text(item.content, source_label=f"Session Turn {idx+1}")
            session_rules.extend(r)
            session_facts.extend(f)
            session_neg_facts.extend(nf)

    # 2. Extract rules & facts from the current message
    curr_rules, curr_facts, curr_neg_facts = _extract_rules_and_facts_from_text(message, source_label="Current Input")

    all_rules = curr_rules + session_rules + BUILTIN_RULES
    all_facts = list(dict.fromkeys(session_facts + curr_facts))
    all_neg_facts = list(dict.fromkeys(session_neg_facts + curr_neg_facts))

    # 3. Run Forward Chaining & Modus Tollens
    # Compute prior derivations from session alone so we don't repeat old conclusions on unrelated turns
    prior_conclusions, _ = _run_forward_chaining(session_facts, session_neg_facts, session_rules + BUILTIN_RULES)
    prior_set = set(prior_conclusions)

    all_derived, all_derivations = _run_forward_chaining(all_facts, all_neg_facts, all_rules)

    # 4. Search Knowledge Base concepts
    kb_matches = _search_knowledge_base(message)

    # Decide if this query was meaningfully handled by KB / Rule Engine
    is_memory_recall = bool(
        re.search(r"\b(?:what did i|remember|earlier|previous|so far|what happens|conclusion|derive)\b", message, re.IGNORECASE)
        and (session_facts or session_rules)
    )

    if is_memory_recall and not curr_facts and not curr_rules:
        derived_conclusions = all_derived
        derivations = all_derivations
    else:
        derived_conclusions = [c for c in all_derived if c not in prior_set]
        derivations = [d for d in all_derivations if d["derived"] not in prior_set]

    if not derivations and not kb_matches and not is_memory_recall:
        return None

    return {
        "session_facts": session_facts,
        "current_facts": curr_facts,
        "rules_loaded": [r.description for r in (curr_rules + session_rules)],
        "derivations": derivations,
        "derived_conclusions": derived_conclusions,
        "kb_matches": kb_matches,
        "is_memory_recall": is_memory_recall,
    }


def build_kb_chat_response(message: str, kb_data: dict) -> ChatResponse:
    """Convert KB & IF-THEN rule inference output into a clean structured ChatResponse."""
    steps: list[SolutionStep] = []
    step_num = 1

    if kb_data["session_facts"]:
        steps.append(
            SolutionStep(
                step_number=step_num,
                title="Recalled from Session Memory",
                explanation="Remembered facts from earlier in this conversation: " + "; ".join(kb_data["session_facts"]),
            )
        )
        step_num += 1

    if kb_data["current_facts"]:
        steps.append(
            SolutionStep(
                step_number=step_num,
                title="Identified Premises / Facts",
                explanation="; ".join(kb_data["current_facts"]),
            )
        )
        step_num += 1

    for d in kb_data["derivations"]:
        steps.append(
            SolutionStep(
                step_number=step_num,
                title=f"Applied Rule ({d['source']})",
                explanation=f"Rule: {d['rule']}. Matched '{d['matched']}' -> Derived: '{d['derived']}'.",
            )
        )
        step_num += 1

    if kb_data["derivations"]:
        conclusions = kb_data["derived_conclusions"]
        answer = "; ".join(c.capitalize() for c in conclusions)
        explanation = (
            f"Applied {len(kb_data['derivations'])} IF-THEN inference step(s) across your premises "
            "and the Knowledge Base to automatically derive the conclusion."
        )
        return ChatResponse(
            answer=answer,
            explanation=explanation,
            steps=steps,
            topic="IF-THEN Rule Inference",
            category="Reasoning & Logic",
            verification=VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Forward-chaining rule inference",
                details="Derived deterministically by applying IF-THEN rules to the stated facts and session memory.",
            ),
            reasoning_computed=kb_data,
            follow_up_suggestions=[
                "What else can we conclude from this?",
                "Explain Modus Ponens",
            ],
        )

    if kb_data["kb_matches"]:
        top = kb_data["kb_matches"][0]
        for idx, match in enumerate(kb_data["kb_matches"], start=1):
            steps.append(
                SolutionStep(
                    step_number=idx,
                    title=f"Knowledge Base Match: {match['title']}",
                    explanation=f"{match['summary']} Example: {match['example']}",
                )
            )
        return ChatResponse(
            answer=str(top["summary"]),
            explanation=f"Found in the Knowledge Base under **{top['title']}**. Example: {top['example']}",
            steps=steps,
            topic=str(top["title"]),
            category="Knowledge Base",
            verification=VerificationInfo(
                verified=True,
                status="Verified computationally",
                method="Knowledge Base lookup",
                details="Retrieved directly from the structured Knowledge Base.",
            ),
            reasoning_computed=kb_data,
            follow_up_suggestions=[
                "Apply an IF-THEN rule example",
                "What is Forward Chaining?",
            ],
        )

    # Session recall without new rule firing
    recalled = kb_data["session_facts"] + kb_data["rules_loaded"]
    return ChatResponse(
        answer="; ".join(recalled) if recalled else "No prior facts recorded yet in this session.",
        explanation="Here is what I remember from our earlier messages in this session.",
        steps=steps,
        topic="Session Memory",
        category="Reasoning & Logic",
        verification=VerificationInfo(
            verified=True,
            status="Verified computationally",
            method="Session history recall",
            details="Extracted facts and rules from previous conversation turns.",
        ),
        reasoning_computed=kb_data,
    )
