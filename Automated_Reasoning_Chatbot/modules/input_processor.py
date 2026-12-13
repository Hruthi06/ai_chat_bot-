"""Input processing module: cleaning, tokenization, keyword matching, and intent extraction."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ProcessedInput:
    raw_text: str
    cleaned_text: str
    keywords: set[str]
    intent: str  # greeting | thanks | bye | add_rule | add_fact | concept | reasoning | recall | unknown
    extracted_conditions: list[str] = field(default_factory=list)
    extracted_conclusion: str = ""
    extracted_fact: str = ""
    target_tokens: set[str] = field(default_factory=set)


_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "for", "with", "and", "or", "can", "could",
    "would", "should", "do", "does", "did", "what", "why", "how", "when",
    "where", "who", "which", "this", "that", "it", "he", "she", "they",
    "person", "me", "my", "about", "tell", "please", "explain", "define",
    "help", "if", "then",
}


def clean_text(text: str) -> str:
    """Lowercase conversion and punctuation/whitespace normalization."""
    lowered = text.strip().lower()
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered


def extract_keywords(text: str) -> set[str]:
    """Extract meaningful lowercase tokens after removing common stopwords."""
    tokens = set(re.findall(r"[a-z0-9_]+", clean_text(text)))
    return {t for t in tokens if t not in _STOPWORDS and len(t) > 1}


def process_input(raw_text: str) -> ProcessedInput:
    """Analyze user text into a structured ProcessedInput object."""
    cleaned = clean_text(raw_text)
    keywords = extract_keywords(cleaned)

    if not cleaned:
        return ProcessedInput(raw_text=raw_text, cleaned_text="", keywords=set(), intent="unknown")

    # 1. Social / basic conversation intents
    if re.match(r"^(?:hi+|hello+|hey+|good\s+(?:morning|afternoon|evening)|namaste)[!.\s]*$", cleaned):
        return ProcessedInput(raw_text=raw_text, cleaned_text=cleaned, keywords=keywords, intent="greeting")

    if re.match(r"^(?:how\s+are\s+you|what'?s\s+up|how\s+do\s+you\s+do)[?!.\s]*$", cleaned):
        return ProcessedInput(raw_text=raw_text, cleaned_text=cleaned, keywords=keywords, intent="how_are_you")

    if re.match(r"^(?:thanks?|thank\s+you(?:\s+very\s+much)?|ty)[!.\s]*$", cleaned):
        return ProcessedInput(raw_text=raw_text, cleaned_text=cleaned, keywords=keywords, intent="thanks")

    if re.match(r"^(?:bye+|goodbye|see\s+you|exit|quit)[!.\s]*$", cleaned):
        return ProcessedInput(raw_text=raw_text, cleaned_text=cleaned, keywords=keywords, intent="bye")

    # 2. Explicit IF-THEN rule input (without a trailing question)
    if_then = re.match(r"^if\s+(.+?)\s+then\s+([^?]+)$", cleaned)
    if if_then and "?" not in cleaned:
        cond_raw = if_then.group(1).strip()
        conc_raw = if_then.group(2).strip().rstrip(".")
        conds = [c.strip().replace(" ", "_") for c in re.split(r"\s+\band\b\s+", cond_raw) if c.strip()]
        return ProcessedInput(
            raw_text=raw_text,
            cleaned_text=cleaned,
            keywords=keywords,
            intent="add_rule",
            extracted_conditions=conds,
            extracted_conclusion=conc_raw.replace(" ", "_"),
        )

    # 3. Explicit Fact input ("fact: ..." or "remember that ...")
    fact_match = re.match(r"^(?:fact:|remember\s+(?:that\s+)?|given\s+(?:that\s+)?)(.+)$", cleaned)
    if fact_match and "?" not in cleaned:
        fact_val = fact_match.group(1).strip().rstrip(".").replace(" ", "_")
        return ProcessedInput(
            raw_text=raw_text,
            cleaned_text=cleaned,
            keywords=keywords,
            intent="add_fact",
            extracted_fact=fact_val,
        )

    # 4. Session memory recall
    if re.search(r"\b(?:previous|earlier|session|remember|chat history)\b", cleaned):
        return ProcessedInput(raw_text=raw_text, cleaned_text=cleaned, keywords=keywords, intent="recall")

    # 5. Concept definition lookup ("What is ...?", "Explain ...", "Define ...")
    if re.match(r"^(?:what\s+is|what\s+are|explain|define)\b", cleaned):
        return ProcessedInput(
            raw_text=raw_text,
            cleaned_text=cleaned,
            keywords=keywords,
            intent="concept",
            target_tokens=keywords,
        )

    # 6. General reasoning / rule-based question
    return ProcessedInput(
        raw_text=raw_text,
        cleaned_text=cleaned,
        keywords=keywords,
        intent="reasoning",
        target_tokens=keywords,
    )
