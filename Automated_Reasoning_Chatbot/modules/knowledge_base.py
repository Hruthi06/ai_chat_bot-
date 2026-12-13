"""SQLite Knowledge Base manager for facts, IF-THEN rules, concepts, and chat history."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "database" / "chatbot.db"


@dataclass(frozen=True)
class FactRecord:
    id: int
    fact: str
    category: str


@dataclass(frozen=True)
class RuleRecord:
    id: int
    rule_name: str
    conditions: list[str]
    conclusion: str
    explanation: str


@dataclass(frozen=True)
class ConceptRecord:
    id: int
    topic: str
    keywords: list[str]
    definition: str
    example: str


@dataclass(frozen=True)
class ChatHistoryRecord:
    id: int
    user_message: str
    bot_response: str
    created_at: str


DEFAULT_FACTS = [
    ("age_above_18", "eligibility"),
    ("has_learner_license", "eligibility"),
    ("knows_python", "programming"),
    ("it_rains", "weather"),
]

DEFAULT_RULES = [
    (
        "Driving Licence Age Check",
        "age_above_18",
        "satisfies_minimum_age",
        "IF age is 18 or above THEN the person satisfies the minimum age condition.",
    ),
    (
        "Driving Licence Basic Conditions",
        "satisfies_minimum_age, has_learner_license",
        "meets_basic_licence_conditions",
        "IF the person satisfies the minimum age condition AND has a valid learner's licence THEN the person meets the basic licence conditions (educational example, not a legal ruling).",
    ),
    (
        "Python to Django Path",
        "knows_python",
        "can_learn_django",
        "Python knowledge is the foundation for learning Django because Django is a Python web framework.",
    ),
    (
        "Rain Effect",
        "it_rains",
        "ground_gets_wet",
        "IF it rains THEN the ground gets wet.",
    ),
    (
        "Wet Ground Effect",
        "ground_gets_wet",
        "road_is_slippery",
        "IF the ground gets wet THEN the road becomes slippery.",
    ),
]

DEFAULT_CONCEPTS = [
    (
        "Python",
        "python, what is python, python programming",
        "Python is a high-level, interpreted, general-purpose programming language known for its readable syntax and rich ecosystem in web development, data science, and Artificial Intelligence.",
        "Example: print('Hello, AI!') or building a web app with Django.",
    ),
    (
        "Artificial Intelligence (AI)",
        "ai, artificial intelligence, what is ai",
        "Artificial Intelligence (AI) is a branch of computer science focused on creating systems capable of performing tasks that typically require human intelligence, such as reasoning, problem-solving, and understanding language.",
        "Example: A rule-based reasoning chatbot using IF-THEN rules and forward chaining.",
    ),
    (
        "Machine Learning (ML)",
        "machine learning, ml, what is machine learning",
        "Machine Learning is a subset of Artificial Intelligence in which algorithms learn patterns from data to make predictions or decisions without being explicitly programmed for every rule.",
        "Example: Predicting housing prices or classifying spam emails from historical examples.",
    ),
    (
        "Forward Chaining",
        "forward chaining, inference, what is forward chaining",
        "Forward chaining is a data-driven reasoning technique that starts with known facts, checks which IF-THEN rules have all their conditions satisfied, derives new facts, and repeats until no more conclusions can be inferred.",
        "Example: Knowing 'age_above_18' and 'has_learner_license' triggers Rule 1 -> 'satisfies_minimum_age', then Rule 2 -> 'meets_basic_licence_conditions'.",
    ),
    (
        "Knowledge Base",
        "knowledge base, kb, what is knowledge base",
        "A Knowledge Base is a structured store of verified facts, domain rules (IF-THEN), and concept definitions used by a reasoning engine to answer questions and infer conclusions.",
        "Example: Storing facts like 'knows_python' and rules like 'IF knows_python THEN can_learn_django'.",
    ),
]


class KnowledgeBase:
    """Manages SQLite persistence for facts, rules, concepts, and chat history."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_defaults()

    def _connect(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return closing(conn)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL DEFAULT 'general'
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_name TEXT NOT NULL,
                    conditions TEXT NOT NULL,
                    conclusion TEXT NOT NULL,
                    explanation TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS concepts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL UNIQUE,
                    keywords TEXT NOT NULL,
                    definition TEXT NOT NULL,
                    example TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_message TEXT NOT NULL,
                    bot_response TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def _seed_defaults(self) -> None:
        with self._connect() as conn:
            fact_count = conn.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
            if fact_count == 0:
                conn.executemany(
                    "INSERT OR IGNORE INTO facts (fact, category) VALUES (?, ?)",
                    DEFAULT_FACTS,
                )

            rule_count = conn.execute("SELECT COUNT(*) FROM rules").fetchone()[0]
            if rule_count == 0:
                conn.executemany(
                    "INSERT INTO rules (rule_name, conditions, conclusion, explanation) VALUES (?, ?, ?, ?)",
                    DEFAULT_RULES,
                )

            concept_count = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
            if concept_count == 0:
                conn.executemany(
                    "INSERT OR IGNORE INTO concepts (topic, keywords, definition, example) VALUES (?, ?, ?, ?)",
                    DEFAULT_CONCEPTS,
                )
            conn.commit()

    # ------------------------------------------------------------------
    # Facts CRUD
    # ------------------------------------------------------------------
    def get_facts(self) -> list[FactRecord]:
        with self._connect() as conn:
            rows = conn.execute("SELECT id, fact, category FROM facts ORDER BY id").fetchall()
        return [FactRecord(id=r["id"], fact=r["fact"], category=r["category"]) for r in rows]

    def add_fact(self, fact: str, category: str = "user") -> None:
        cleaned = fact.strip().lower().replace(" ", "_")
        if not cleaned:
            return
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO facts (fact, category) VALUES (?, ?)",
                (cleaned, category.strip() or "user"),
            )
            conn.commit()

    # ------------------------------------------------------------------
    # Rules CRUD
    # ------------------------------------------------------------------
    def get_rules(self) -> list[RuleRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, rule_name, conditions, conclusion, explanation FROM rules ORDER BY id"
            ).fetchall()
        rules: list[RuleRecord] = []
        for r in rows:
            conds = [c.strip().lower() for c in r["conditions"].split(",") if c.strip()]
            rules.append(
                RuleRecord(
                    id=r["id"],
                    rule_name=r["rule_name"],
                    conditions=conds,
                    conclusion=r["conclusion"].strip().lower(),
                    explanation=r["explanation"],
                )
            )
        return rules

    def add_rule(self, rule_name: str, conditions: list[str], conclusion: str, explanation: str) -> None:
        cond_str = ", ".join(c.strip().lower().replace(" ", "_") for c in conditions if c.strip())
        conc_str = conclusion.strip().lower().replace(" ", "_")
        if not cond_str or not conc_str:
            return
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO rules (rule_name, conditions, conclusion, explanation) VALUES (?, ?, ?, ?)",
                (rule_name.strip() or "Custom Rule", cond_str, conc_str, explanation.strip()),
            )
            conn.commit()

    # ------------------------------------------------------------------
    # Concepts Search
    # ------------------------------------------------------------------
    def get_concepts(self) -> list[ConceptRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, topic, keywords, definition, example FROM concepts ORDER BY id"
            ).fetchall()
        return [
            ConceptRecord(
                id=r["id"],
                topic=r["topic"],
                keywords=[k.strip().lower() for k in r["keywords"].split(",") if k.strip()],
                definition=r["definition"],
                example=r["example"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Chat History CRUD
    # ------------------------------------------------------------------
    def save_chat_turn(self, user_message: str, bot_response: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO chat_history (user_message, bot_response) VALUES (?, ?)",
                (user_message, bot_response),
            )
            conn.commit()

    def get_chat_history(self, limit: int = 50) -> list[ChatHistoryRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, user_message, bot_response, created_at FROM chat_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            ChatHistoryRecord(
                id=r["id"],
                user_message=r["user_message"],
                bot_response=r["bot_response"],
                created_at=str(r["created_at"]),
            )
            for r in reversed(rows)
        ]

    def clear_chat_history(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chat_history")
            conn.commit()
