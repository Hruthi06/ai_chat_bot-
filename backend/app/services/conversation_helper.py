"""Basic conversational intent handler for greetings, small talk, and assistant capabilities."""

from __future__ import annotations

import re

from app.schemas.responses import ChatResponse, VerificationInfo

_GREETING_RE = re.compile(
    r"^(?:hi+|hello+|hey+|hii+|heyy+|good\s+(?:morning|afternoon|evening)|greetings|namaste)(?:[\s!.,?]*|[\s,]+(?:mathgenius|there|bot|ai).*)$",
    re.IGNORECASE,
)
_HOW_ARE_YOU_RE = re.compile(
    r"^(?:how\s+are\s+you(?:\s+doing)?|how(?:'s|\s+is)\s+it\s+going|how\s+do\s+you\s+do|what(?:'s|\s+is)\s+up|sup)\b[?!.\s]*$",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^(?:thanks?(?:\s+you)?|thank\s+you(?:\s+(?:so\s+much|very\s+much))?|ty|thx|appreciate\s+it|great\s+help|awesome|nice)[!.\s]*$",
    re.IGNORECASE,
)
_BYE_RE = re.compile(
    r"^(?:bye+|goodbye|see\s+you(?:\s+later)?|take\s+care|good\s*night|cya)[!.\s]*$",
    re.IGNORECASE,
)
_IDENTITY_RE = re.compile(
    r"^(?:who\s+are\s+you|what\s+are\s+you|what\s+is\s+your\s+name|what\s+can\s+you\s+do|help\s+me|what\s+do\s+you\s+do)\b[?!.\s]*$",
    re.IGNORECASE,
)


def try_basic_conversation_reply(message: str, user_name: str | None = None) -> ChatResponse | None:
    """Return a natural conversational reply for basic social/help messages, or None otherwise."""
    text = message.strip()
    if not text or len(text) > 160:
        return None

    who = f" {user_name}" if user_name else ""
    verif = VerificationInfo(verified=False, status="Verification unavailable")

    if _GREETING_RE.match(text):
        return ChatResponse(
            answer=f"Hello{who}! How can I help you today?",
            explanation=(
                f"Hi{who}! I'm **MathGenius AI** — your assistant for mathematics, logic puzzles, "
                "step-by-step explanations, graphing, and practice. Ask me a question or pick a suggestion below."
            ),
            topic="Conversation",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "Solve 2x + 5 = 15",
                "What is 25% of 800?",
                "A is taller than B. B is taller than C. Who is the tallest?",
            ],
        )

    if _HOW_ARE_YOU_RE.match(text):
        return ChatResponse(
            answer="I'm doing great and ready to help!",
            explanation=(
                f"Doing well{who}, thanks for asking! What would you like to explore today — "
                "an equation, calculus problem, graph, or a logic puzzle?"
            ),
            topic="Conversation",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "Differentiate x^3 + 2x",
                "Explain the Pythagorean theorem",
                "Find the next number in 2, 6, 12, 20, 30",
            ],
        )

    if _IDENTITY_RE.match(text):
        return ChatResponse(
            answer="I am MathGenius AI — your Mathematics, Logic & Reasoning Assistant.",
            explanation=(
                "I can help you with:\n"
                "• **Mathematics**: Arithmetic, Algebra, Geometry, Trigonometry, Calculus, Statistics, and Matrices (verified with SymPy).\n"
                "• **Logic & Reasoning**: Syllogisms, truth tables, number series, seating/ordering puzzles, and aptitude questions.\n"
                "• **Tools**: Interactive Graphing, Scientific Calculator, Image Question Upload, and Practice Mode."
            ),
            topic="Capabilities",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "Solve x^2 - 5x + 6 = 0",
                "Calculate the mean of 10, 20, 30, 40",
                "Factor x^2 - 9",
            ],
        )

    if _THANKS_RE.match(text):
        return ChatResponse(
            answer="You're very welcome!",
            explanation=f"Happy to help{who}! Let me know whenever you have another math or reasoning question.",
            topic="Conversation",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "Solve another equation",
                "Try a practice question",
            ],
        )

    if _BYE_RE.match(text):
        return ChatResponse(
            answer=f"Goodbye{who}! Happy learning!",
            explanation="See you next time. Your local chat history is saved in this browser whenever you return.",
            topic="Conversation",
            category="Conversation",
            verification=verif,
        )

    return None
