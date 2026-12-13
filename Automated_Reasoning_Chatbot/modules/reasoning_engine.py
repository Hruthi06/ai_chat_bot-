"""Rule-Based Forward-Chaining Reasoning Engine."""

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
    answer_type: str  # conversation | concept | inference | rule_added | fact_added | recall | unknown
    summary: str
    initial_facts: list[str] = field(default_factory=list)
    derived_facts: list[str] = field(default_factory=list)
    fired_rules: list[FiredRuleStep] = field(default_factory=list)
    matched_concept: ConceptRecord | None = None
    session_turns: list[tuple[str, str]] = field(default_factory=list)


class ReasoningEngine:
    """Applies forward chaining over SQLite facts/rules + session facts/rules."""

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb
        self.session_memory: list[tuple[str, str]] = []

    def clear_session(self) -> None:
        self.session_memory.clear()

    def forward_chain(self, extra_facts: list[str] | None = None) -> tuple[list[str], list[str], list[FiredRuleStep]]:
        """Run forward chaining until no new conclusions can be derived."""
        db_facts = [f.fact for f in self.kb.get_facts()]
        initial = list(dict.fromkeys(db_facts + (extra_facts or [])))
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
                if all(cond in known for cond in rule.conditions):
                    fired_ids.add(rule.id)
                    if rule.conclusion not in known:
                        known.add(rule.conclusion)
                        derived.append(rule.conclusion)
                    fired_steps.append(
                        FiredRuleStep(
                            rule_name=rule.rule_name,
                            matched_conditions=list(rule.conditions),
                            derived_fact=rule.conclusion,
                            explanation=rule.explanation,
                        )
                    )
                    changed = True

        return initial, derived, fired_steps

    def search_concept(self, processed: ProcessedInput) -> ConceptRecord | None:
        """Find the best-matching concept in the Knowledge Base."""
        concepts = self.kb.get_concepts()
        q = processed.cleaned_text
        q_tokens = set(re.findall(r"[a-z0-9]+", q))

        best_score = 0
        best_concept: ConceptRecord | None = None

        for concept in concepts:
            score = 0
            for kw in concept.keywords:
                if kw == q.rstrip("?.!"):
                    score += 20
                elif kw in q:
                    score += 8
            topic_tokens = set(re.findall(r"[a-z0-9]+", concept.topic.lower()))
            score += len(q_tokens & topic_tokens) * 3
            if score > best_score:
                best_score = score
                best_concept = concept

        return best_concept if best_score >= 3 else None

    def _select_relevant_inference(
        self,
        processed: ProcessedInput,
        initial: list[str],
        derived: list[str],
        fired_steps: list[FiredRuleStep],
    ) -> list[FiredRuleStep]:
        """Filter fired rules relevant to the user's question tokens."""
        q_tokens = processed.keywords
        if not q_tokens:
            return []

        # Map semantic synonyms so natural questions match rule identifiers
        expanded_tokens = set(q_tokens)
        if "licence" in expanded_tokens or "license" in expanded_tokens or "driving" in expanded_tokens:
            expanded_tokens.update({"age", "learner", "minimum", "meets", "basic", "conditions", "eligible"})
        if "django" in expanded_tokens or "python" in expanded_tokens:
            expanded_tokens.update({"knows", "learn", "can"})
        if "rain" in expanded_tokens or "rains" in expanded_tokens or "raining" in expanded_tokens or "wet" in expanded_tokens:
            expanded_tokens.update({"ground", "slippery", "road", "it_rains"})

        relevant: list[FiredRuleStep] = []
        relevant_facts: set[str] = set()

        # First pass: direct match on conclusion, rule name, or explanation
        for step in fired_steps:
            haystack = " ".join(
                [step.rule_name, step.derived_fact, step.explanation] + step.matched_conditions
            ).lower().replace("_", " ")
            hay_tokens = set(re.findall(r"[a-z0-9]+", haystack))
            if expanded_tokens & hay_tokens:
                relevant.append(step)
                relevant_facts.update(step.matched_conditions)
                relevant_facts.add(step.derived_fact)

        # Second pass: include upstream prerequisite rules that produced matched conditions
        if relevant:
            added = True
            while added:
                added = False
                for step in fired_steps:
                    if step not in relevant and step.derived_fact in relevant_facts:
                        relevant.insert(0, step)
                        relevant_facts.update(step.matched_conditions)
                        added = True

        # Preserve forward-chaining order
        ordered = [s for s in fired_steps if s in relevant]
        return ordered

    def reason(self, processed: ProcessedInput) -> ReasoningOutcome:
        """Execute reasoning pipeline for a processed user input."""
        intent = processed.intent

        if intent == "greeting":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="Hello! I am the Automated Reasoning Chatbot. Ask me a question, test an IF-THEN rule, or explore the Knowledge Base.",
            )
        if intent == "how_are_you":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="I am running smoothly and ready to reason over facts and IF-THEN rules! What would you like to ask?",
            )
        if intent == "thanks":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="You are welcome! Let me know if you want to test another rule or question.",
            )
        if intent == "bye":
            return ReasoningOutcome(
                found=True,
                answer_type="conversation",
                summary="Goodbye! Your chat history is saved in the SQLite database.",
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
                summary=f"Saved rule: IF {' AND '.join(processed.extracted_conditions)} THEN {processed.extracted_conclusion}.",
                initial_facts=initial,
                derived_facts=derived,
                fired_rules=fired,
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

        # Run forward-chaining inference for reasoning / goal questions
        initial, derived, fired = self.forward_chain()
        relevant_steps = self._select_relevant_inference(processed, initial, derived, fired)
        if relevant_steps:
            final_fact = relevant_steps[-1].derived_fact.replace("_", " ")
            return ReasoningOutcome(
                found=True,
                answer_type="inference",
                summary=f"Derived conclusion: {final_fact}.",
                initial_facts=initial,
                derived_facts=[s.derived_fact for s in relevant_steps],
                fired_rules=relevant_steps,
            )

        # Fallback concept search if user phrased a concept question without "What is..."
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
            summary="I do not have enough facts or IF-THEN rules in my knowledge base to answer that question.",
        )
