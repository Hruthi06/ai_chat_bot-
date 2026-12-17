"""Response generation module: formats answers and step-by-step reasoning explanations."""

from __future__ import annotations

from dataclasses import dataclass

from modules.reasoning_engine import ReasoningOutcome


@dataclass
class BotReply:
    answer: str
    explanation: str
    answer_type: str


def generate_response(outcome: ReasoningOutcome) -> BotReply:
    """Format a ReasoningOutcome into a clear answer and transparent reasoning trace."""
    if outcome.answer_type == "conversation":
        return BotReply(
            answer=outcome.summary,
            explanation="Matched basic conversational intent.",
            answer_type="conversation",
        )

    if outcome.answer_type == "concept" and outcome.matched_concept:
        c = outcome.matched_concept
        answer = f"{c.topic}: {c.definition}\n{c.example}"
        explanation = (
            f"Reasoning Steps:\n"
            f"1. Searched the Knowledge Base concepts table.\n"
            f"2. Matched topic '{c.topic}' via keyword search.\n"
            f"3. Retrieved stored definition and example."
        )
        return BotReply(answer=answer, explanation=explanation, answer_type="concept")

    if outcome.answer_type in ("inference", "rule_added", "fact_added"):
        lines = ["Reasoning Steps (Forward Chaining):"]
        if outcome.initial_facts:
            lines.append(f"• Known Facts: {', '.join(outcome.initial_facts)}")
        for idx, step in enumerate(outcome.fired_rules, start=1):
            conds = " AND ".join(step.matched_conditions)
            lines.append(
                f"Step {idx} [{step.rule_name}]: IF {conds} THEN {step.derived_fact} "
                f"({step.explanation})"
            )

        if outcome.answer_type == "inference" and outcome.fired_rules:
            final_conclusion = outcome.fired_rules[-1].derived_fact.replace("_", " ")
            answer = (
                f"Conclusion: {final_conclusion.capitalize()}.\n"
                f"({outcome.fired_rules[-1].explanation})"
            )
        elif outcome.fired_rules:
            derived_str = ", ".join(s.derived_fact.replace("_", " ") for s in outcome.fired_rules)
            answer = f"{outcome.summary}\nNew derived conclusions: {derived_str}."
        else:
            answer = outcome.summary

        if outcome.contradictions:
            warning = "\n".join(outcome.contradictions)
            answer = f"{answer}\n\nWarning:\n{warning}"
            lines.append(f"• Contradiction Check: {'; '.join(outcome.contradictions)}")

        return BotReply(
            answer=answer,
            explanation="\n".join(lines),
            answer_type=outcome.answer_type,
        )

    if outcome.answer_type == "recall":
        if not outcome.session_turns:
            return BotReply(
                answer=outcome.summary,
                explanation="Session memory is currently empty.",
                answer_type="recall",
            )
        history_lines = [f"Turn {i}: You asked '{u}'" for i, (u, _) in enumerate(outcome.session_turns, start=1)]
        return BotReply(
            answer=outcome.summary + "\n" + "\n".join(history_lines),
            explanation="Retrieved previous turns from active session memory.",
            answer_type="recall",
        )

    # Unknown question handling — never invent answers
    return BotReply(
        answer=(
            "I don't know the answer to that yet because my knowledge base does not contain "
            "supporting facts or IF-THEN rules for it.\n"
            "You can teach me using 'Fact: <fact>' or 'IF <condition> THEN <conclusion>'."
        ),
        explanation=(
            "Reasoning Steps:\n"
            "1. Searched Knowledge Base concepts — no match found.\n"
            "2. Ran forward chaining across stored facts & rules — no relevant rule fired.\n"
            "3. Returned an honest unknown-question response without inventing facts."
        ),
        answer_type="unknown",
    )
