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
    r"^(?:(?:hi+|hello+|hey+)[!.,\s]+)?(?:who\s+are\s+you|what\s+are\s+you|what\s+is\s+your\s+name|what\s+can\s+you\s+(?:do|help(?:\s+me)?\s+with)|help\s+me|what\s+do\s+you\s+do)\b[?!.\s]*$",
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
                f"Hi{who}! I'm **Reasoning Chatbot** — I can search my knowledge base, apply IF-THEN rules, "
                "derive conclusions step by step, solve math, and remember our conversation during this session."
            ),
            topic="Conversation",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "IF it rains THEN the ground gets wet. It rains. What happens?",
                "All humans are mortal. Socrates is a human.",
                "What is Forward Chaining?",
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
            answer="I am Reasoning Chatbot — a Knowledge-Base & Rule-Based Reasoning Assistant.",
            explanation=(
                "I can help you with:\n"
                "• **IF-THEN Rule Inference**: Apply conditional rules and automatically derive conclusions.\n"
                "• **Knowledge Base Search**: Look up concepts, definitions, and logical principles.\n"
                "• **Session Memory**: Remember facts and rules from earlier turns in your conversation.\n"
                "• **Step-by-Step Explanations & Math**: Explain every reasoning step clearly."
            ),
            topic="Capabilities",
            category="Conversation",
            verification=verif,
            follow_up_suggestions=[
                "IF battery is 0% THEN the device turns off. Battery is 0%.",
                "What is Modus Ponens?",
                "Solve 2x + 5 = 15",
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
