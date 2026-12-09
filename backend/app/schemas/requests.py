"""API Request schemas with strict validation."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


LearningMode = Literal["learning", "quick"]
DomainMode = Literal["mathematics", "logic_reasoning", "mixed"]
DifficultyLevel = Literal["beginner", "intermediate", "advanced"]


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=6000)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=30)
    learning_mode: LearningMode = "learning"
    domain_mode: DomainMode = "mixed"

    @field_validator("message")
    @classmethod
    def strip_message(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class SolveRequest(BaseModel):
    expression: str = Field(..., min_length=1, max_length=1000)
    operation: Literal[
        "auto",
        "evaluate",
        "simplify",
        "expand",
        "factor",
        "solve",
        "differentiate",
        "integrate",
        "limit",
        "matrix_det",
        "matrix_inv",
        "matrix_eigen",
        "matrix_add",
        "matrix_sub",
        "matrix_mul",
        "matrix_solve",
        "stats",
        "trigsimp",
    ] = "auto"
    variable: str = Field(default="x", min_length=1, max_length=16)
    lower_limit: str | None = Field(default=None, max_length=100)
    upper_limit: str | None = Field(default=None, max_length=100)
    point: str | None = Field(default=None, max_length=100)
    order: int = Field(default=1, ge=1, le=6)
    secondary_expression: str | None = Field(default=None, max_length=1000)


class CalculateRequest(BaseModel):
    expression: str = Field(..., min_length=1, max_length=500)


class ExplainRequest(BaseModel):
    topic_or_expression: str = Field(..., min_length=1, max_length=2000)
    learning_mode: LearningMode = "learning"
    domain_mode: DomainMode = "mixed"


class GraphRequest(BaseModel):
    expressions: list[str] = Field(..., min_length=1, max_length=6)
    x_min: float = Field(default=-10.0, ge=-10000.0, le=10000.0)
    x_max: float = Field(default=10.0, ge=-10000.0, le=10000.0)
    num_points: int = Field(default=400, ge=50, le=1000)

    @field_validator("x_max")
    @classmethod
    def validate_domain(cls, v: float, info) -> float:
        x_min = info.data.get("x_min", -10.0)
        if v <= x_min:
            raise ValueError("x_max must be greater than x_min.")
        return v


class VerifyRequest(BaseModel):
    problem: str = Field(..., min_length=1, max_length=1000)
    proposed_answer: str = Field(..., min_length=1, max_length=1000)
    operation: Literal["auto", "equation", "derivative", "integral", "numeric", "matrix"] = "auto"
    variable: str = Field(default="x", min_length=1, max_length=16)


class PracticeRequest(BaseModel):
    topic: str = Field(default="Algebra", min_length=1, max_length=100)
    difficulty: DifficultyLevel = "intermediate"
    question_type: Literal[
        "multiple_choice",
        "short_answer",
        "puzzle",
        "true_false",
        "sequence",
        "analytical",
    ] = "multiple_choice"


class PracticeCheckRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    correct_answer: str = Field(..., min_length=1, max_length=1000)
    user_answer: str = Field(..., min_length=1, max_length=1000)
    topic: str = Field(default="Mathematics", max_length=100)
    question_type: str = Field(default="short_answer", max_length=50)


class ReasoningSolveRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=6000)
    category: str = Field(default="auto", max_length=80)
    options: list[str] = Field(default_factory=list, max_length=8)
    difficulty: DifficultyLevel = "intermediate"
    learning_mode: LearningMode = "learning"


class ReasoningHintRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=6000)
    category: str = Field(default="auto", max_length=80)
    options: list[str] = Field(default_factory=list, max_length=8)


class TruthTableRequest(BaseModel):
    expression: str = Field(..., min_length=1, max_length=400)
    compare_expression: str | None = Field(default=None, max_length=400)
    premises: list[str] = Field(default_factory=list, max_length=10)
    conclusion: str | None = Field(default=None, max_length=400)


class SequenceRequest(BaseModel):
    terms: str = Field(..., min_length=1, max_length=500)
