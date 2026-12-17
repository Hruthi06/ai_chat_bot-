"""Rule-based reasoning engine with forward chaining, backward chaining,
contradiction detection, and rule-based explanations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from modules.input_processor import ProcessedInput
from modules.knowledge_base import ConceptRecord, KnowledgeBase, RuleRecord


@dataclass
class FiredRuleStep:
    rule_name: str
    matched_conditions: list[str]
    derived_fact: str
    explanation: str


@dataclass
class ReasoningOutcome:
    found: bool
    answer_type: str
    summary: str
    initial_facts: list[str] = field(default_factory=list)
    derived_facts: list[str] = field(default_factory=list)
    fired_rules: list[FiredRuleStep] = field(default_factory=list)
    matched_concept: ConceptRecord | None = None
    session_turns: list[tuple[str, str]] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)


class ReasoningEngine:
    """Applies forward and backward chaining over the SQLite Knowledge Base."""

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb
        self.session_memory: list[tuple[str, str]] = []

    @staticmethod
    def _normalise_fact(fact: str) -> str:
        return re.sub(r"\s+", "_", fact.strip().lower())

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", text.lower().replace("_", " ")))

    def clear_session(self) -> None:
        self.session_memory.clear()

    # ---------------------------------------------------------
    # Forward chaining
    # ---------------------------------------------------------

    def forward_chain(
        self,
        extra_facts: list[str] | None = None,
    ) -> tuple[list[str], list[str], list[FiredRuleStep]]:
        """Derive all conclusions supported by the currently known facts."""
        db_facts = [f.fact for f in self.kb.get_facts()]

        initial = list(dict.fromkeys(
            self._normalise_fact(f)
            for f in db_facts + (extra_facts or [])
            if f.strip()
        ))

        known = set(initial)
        rules: list[RuleRecord] = self.kb.get_rules()

        fired_steps: list[FiredRuleStep] = []
        fired_ids: set[int] = set()
        derived: list[str] = []

        changed = True
        while changed:
            changed = False
            for rule in rules:
                if rule.id in fired_ids:
                    continue

                conditions = [self._normalise_fact(c) for c in rule.conditions]
                conclusion = self._normalise_fact(rule.conclusion)

                if all(condition in known for condition in conditions):
                    fired_ids.add(rule.id)

                    if conclusion not in known:
                        known.add(conclusion)
                        derived.append(conclusion)
                        changed = True

                    fired_steps.append(
                        FiredRuleStep(
                            rule_name=rule.rule_name,
                            matched_conditions=conditions,
                            derived_fact=conclusion,
                            explanation=rule.explanation,
                        )
                    )

        return initial, derived, fired_steps

    # ---------------------------------------------------------
    # Backward chaining
    # ---------------------------------------------------------

    def backward_chain(
        self,
        goal: str,
        extra_facts: list[str] | None = None,
    ) -> tuple[bool, list[FiredRuleStep]]:
        """Try to prove a goal by working backwards through the rules."""
        facts = {self._normalise_fact(f.fact) for f in self.kb.get_facts()}
        facts.update(
            self._normalise_fact(f)
            for f in (extra_facts or [])
            if f.strip()
        )

        rules = self.kb.get_rules()
        visiting: set[str] = set()
        memo: dict[str, tuple[bool, list[FiredRuleStep]]] = {}

        def prove(target: str) -> tuple[bool, list[FiredRuleStep]]:
            target = self._normalise_fact(target)

            if target in facts:
                return True, []

            if target in memo:
                return memo[target]

            # Prevent circular rules from causing infinite recursion.
            if target in visiting:
                return False, []

            visiting.add(target)

            for rule in rules:
                conclusion = self._normalise_fact(rule.conclusion)
                if conclusion != target:
                    continue

                proof_steps: list[FiredRuleStep] = []
                all_conditions_proven = True

                for condition in rule.conditions:
                    success, condition_steps = prove(condition)
                    if not success:
                        all_conditions_proven = False
                        break
                    proof_steps.extend(condition_steps)

                if all_conditions_proven:
                    step = FiredRuleStep(
                        rule_name=rule.rule_name,
                        matched_conditions=[self._normalise_fact(c) for c in rule.conditions],
                        derived_fact=target,
                        explanation=rule.explanation,
                    )
                    proof_steps.append(step)
                    visiting.remove(target)
                    memo[target] = (True, proof_steps)
                    return True, proof_steps

            visiting.remove(target)
            memo[target] = (False, [])
            return False, []

        return prove(goal)

    # ---------------------------------------------------------
    # Contradiction detection
    # ---------------------------------------------------------

    def detect_contradictions(self, facts: list[str]) -> list[str]:
        """Detect explicit positive/negative fact pairs (e.g. rain and not_rain)."""
        known = {self._normalise_fact(f) for f in facts}
        contradictions: list[str] = []

        for fact in sorted(known):
            if fact.startswith("not_"):
                positive = fact[4:]
                if positive in known:
                    contradictions.append(
                        f"Contradiction detected: '{positive}' and '{fact}' are both present."
                    )

        return contradictions

    # ---------------------------------------------------------
    # Goal selection
    # ---------------------------------------------------------

    def _select_goal(self, processed: ProcessedInput) -> str | None:
        """Choose a likely rule conclusion based on question keywords."""
        query_tokens = set(processed.keywords)
        if not query_tokens:
            return None

        expanded = set(query_tokens)
        if {"rain", "rains", "raining", "wet"} & expanded:
            expanded.update({"ground", "slippery", "road", "it", "rains"})
        if {"licence", "license", "driving"} & expanded:
            expanded.update({"age", "learner", "minimum", "eligible", "conditions", "meets"})
        if {"django", "python"} & expanded:
            expanded.update({"knows", "learn", "can"})

        best_goal: str | None = None
        best_score = 0

        for rule in self.kb.get_rules():
            goal = self._normalise_fact(rule.conclusion)
            goal_tokens = self._tokens(goal)
            score = len(expanded & goal_tokens)
            if score > best_score:
                best_score = score
                best_goal = goal

        return best_goal if best_score > 0 else None

    # ---------------------------------------------------------
    # Concept search
    # ---------------------------------------------------------

    def search_concept(self, processed: ProcessedInput) -> ConceptRecord | None:
        concepts = self.kb.get_concepts()
        query = processed.cleaned_text
        query_tokens = self._tokens(query)

        best_score = 0
        best_concept: ConceptRecord | None = None

        for concept in concepts:
            score = 0
            for keyword in concept.keywords:
                if keyword == query.rstrip("?.!"):
                    score += 20
                elif keyword in query:
                    score += 8

            topic_tokens = self._tokens(concept.topic)
            score += len(query_tokens & topic_tokens) * 3

            if score > best_score:
                best_score = score
                best_concept = concept

        return best_concept if best_score >= 3 else None

    # ---------------------------------------------------------
    # Relevant inference selection
    # ---------------------------------------------------------

    def _select_relevant_inference(
        self,
        processed: ProcessedInput,
        initial: list[str],
        derived: list[str],
        fired_steps: list[FiredRuleStep],
    ) -> list[FiredRuleStep]:
        query_tokens = set(processed.keywords)
        if not query_tokens:
            return []

        expanded = set(query_tokens)
        if {"licence", "license", "driving"} & expanded:
            expanded.update({"age", "learner", "minimum", "meets", "basic", "conditions", "eligible"})
        if {"django", "python"} & expanded:
            expanded.update({"knows", "learn", "can"})
        if {"rain", "rains", "raining", "wet"} & expanded:
            expanded.update({"ground", "slippery", "road", "it"})

        relevant: list[FiredRuleStep] = []
        relevant_facts: set[str] = set()

        for step in fired_steps:
            haystack = " ".join(
                [step.rule_name, step.derived_fact, step.explanation] + step.matched_conditions
            )
            if expanded & self._tokens(haystack):
                relevant.append(step)
                relevant_facts.update(step.matched_conditions)
                relevant_facts.add(step.derived_fact)

        if relevant:
            changed = True
            while changed:
                changed = False
                for step in fired_steps:
                    if step not in relevant and step.derived_fact in relevant_facts:
                        relevant.insert(0, step)
                        relevant_facts.update(step.matched_conditions)
                        changed = True

        return [step for step in fired_steps if step in relevant]

    # ---------------------------------------------------------
    # Main reasoning pipeline
    # ---------------------------------------------------------

    def reason(self, processed: ProcessedInput) -> ReasoningOutcome:
        intent = processed.intent

        if intent == "greeting":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="Hello! I am the Automated Reasoning Chatbot. Ask me a question or test an IF-THEN rule.",
            )

        if intent == "how_are_you":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="I am running smoothly and ready to reason!",
            )

        if intent == "thanks":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="You are welcome! Ask me another question.",
            )

        if intent == "bye":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="Goodbye! Your chat history is saved in the database.",
            )

        if intent == "add_rule":
            self.kb.add_rule(
                rule_name="User Defined Rule",
                conditions=processed.extracted_conditions,
                conclusion=processed.extracted_conclusion,
                explanation=f"User rule: {processed.raw_text}",
            )
            initial, derived, fired = self.forward_chain()
            return ReasoningOutcome(
                found=True,
                answer_type="rule_added",
                summary=(
                    f"Saved rule: IF {' AND '.join(processed.extracted_conditions)} "
                    f"THEN {processed.extracted_conclusion}."
                ),
                initial_facts=initial,
                derived_facts=derived,
                fired_rules=fired,
                contradictions=self.detect_contradictions(initial + derived),
            )

        if intent == "add_fact":
            self.kb.add_fact(processed.extracted_fact, category="user")
            initial, derived, fired = self.forward_chain()
            return ReasoningOutcome(
                found=True,
                answer_type="fact_added",
                summary=f"Stored fact '{processed.extracted_fact}' in the Knowledge Base.",
                initial_facts=initial,
                derived_facts=derived,
                fired_rules=fired,
                contradictions=self.detect_contradictions(initial + derived),
            )

        if intent == "recall":
            return ReasoningOutcome(
                found=True,
                answer_type="recall",
                summary=(
                    f"I remember {len(self.session_memory)} turn(s) from this session."
                    if self.session_memory
                    else "We have not exchanged any prior questions in this session yet."
                ),
                session_turns=list(self.session_memory),
            )

        if intent == "concept":
            concept = self.search_concept(processed)
            if concept:
                return ReasoningOutcome(
                    found=True,
                    answer_type="concept",
                    summary=concept.definition,
                    matched_concept=concept,
                )

        # Run forward chaining.
        initial, derived, fired = self.forward_chain()
        contradictions = self.detect_contradictions(initial + derived)

        # Try backward chaining for the most likely goal.
        goal = self._select_goal(processed)
        if goal:
            proven, proof_steps = self.backward_chain(goal)
            if proven and proof_steps:
                final_fact = proof_steps[-1].derived_fact.replace("_", " ")
                return ReasoningOutcome(
                    found=True,
                    answer_type="inference",
                    summary=f"Derived conclusion: {final_fact}.",
                    initial_facts=initial,
                    derived_facts=[step.derived_fact for step in proof_steps],
                    fired_rules=proof_steps,
                    contradictions=contradictions,
                )

        # Fall back to forward-chaining results.
        relevant = self._select_relevant_inference(processed, initial, derived, fired)
        if relevant:
            final_fact = relevant[-1].derived_fact.replace("_", " ")
            return ReasoningOutcome(
                found=True,
                answer_type="inference",
                summary=f"Derived conclusion: {final_fact}.",
                initial_facts=initial,
                derived_facts=[step.derived_fact for step in relevant],
                fired_rules=relevant,
                contradictions=contradictions,
            )

        # Try concept search as a final fallback.
        concept = self.search_concept(processed)
        if concept:
            return ReasoningOutcome(
                found=True,
                answer_type="concept",
                summary=concept.definition,
                matched_concept=concept,
            )

        return ReasoningOutcome(
            found=False,
            answer_type="unknown",
            summary="I do not have enough facts or IF-THEN rules in my Knowledge Base to answer that question.",
            initial_facts=initial,
            derived_facts=derived,
            contradictions=contradictions,
        )
