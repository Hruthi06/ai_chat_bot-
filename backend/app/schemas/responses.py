"""API Response schemas."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


VerificationStatus = Literal[
    "Verified computationally",
    "Numerical verification",
    "Symbolically verified",
    "Verification unavailable",
]


class VerificationInfo(BaseModel):
    verified: bool = False
    status: VerificationStatus = "Verification unavailable"
    method: str | None = None
    details: str | None = None


class SolutionStep(BaseModel):
    step_number: int
    title: str
    explanation: str
    expression_latex: str | None = None


class ChatResponse(BaseModel):
    answer: str
    explanation: str
    steps: list[SolutionStep] = Field(default_factory=list)
    formula: str | None = None
    verification: VerificationInfo = Field(default_factory=VerificationInfo)
    topic: str = "General"
    category: str = "Mathematics"
    follow_up_suggestions: list[str] = Field(default_factory=list)
    math_computed: dict | None = None
    reasoning_computed: dict | None = None
    ai_used: bool = False
    ai_notice: str | None = None
    learning_tip: str | None = None
    practice_prompt: str | None = None


class SolveResponse(BaseModel):
    problem: str
    operation: str
    answer: str
    latex: str | None = None
    numeric_approximation: str | None = None
    steps: list[SolutionStep] = Field(default_factory=list)
    topic: str = "Mathematics"
    verification: VerificationInfo = Field(default_factory=VerificationInfo)


class CalculateResponse(BaseModel):
    expression: str
    exact_result: str
    decimal_result: str | None = None
    latex: str | None = None
    verification: VerificationInfo = Field(default_factory=VerificationInfo)


class GraphTrace(BaseModel):
    expression: str
    label: str
    latex: str | None = None
    x: list[float]
    y: list[float | None]
    valid: bool = True
    error: str | None = None


class GraphResponse(BaseModel):
    traces: list[GraphTrace]
    x_min: float
    x_max: float


class ImageQuestionResponse(BaseModel):
    extracted_question: str
    detected_options: list[str] = Field(default_factory=list)
    category: str = "Mathematics"
    is_uncertain: bool = False
    uncertainty_note: str | None = None
    answer: str
    explanation: str
    steps: list[SolutionStep] = Field(default_factory=list)
    formula: str | None = None
    verification: VerificationInfo = Field(default_factory=VerificationInfo)
    follow_up_suggestions: list[str] = Field(default_factory=list)
    ai_used: bool = False
    ai_notice: str | None = None


class PracticeQuestionResponse(BaseModel):
    question: str
    topic: str
    difficulty: str
    question_type: str
    options: list[str] = Field(default_factory=list)
    hint: str | None = None
    correct_answer: str
    explanation: str
    steps: list[SolutionStep] = Field(default_factory=list)
    verification: VerificationInfo = Field(default_factory=VerificationInfo)
    source: Literal["ai", "sympy_engine"] = "ai"
    ai_notice: str | None = None


class PracticeCheckResponse(BaseModel):
    is_correct: bool | None = None
    verdict: str
    feedback: str
    correct_answer: str
    verification: VerificationInfo = Field(default_factory=VerificationInfo)


class ReasoningOptionAnalysis(BaseModel):
    option: str
    status: Literal["correct", "incorrect", "uncertain"] = "uncertain"
    reason: str


class ReasoningResponse(BaseModel):
    question: str
    category: str
    relevant_information: list[str] = Field(default_factory=list)
    rules_or_conditions: list[str] = Field(default_factory=list)
    steps: list[SolutionStep] = Field(default_factory=list)
    option_analysis: list[ReasoningOptionAnalysis] = Field(default_factory=list)
    answer: str
    explanation: str
    verification: VerificationInfo = Field(default_factory=VerificationInfo)
    follow_up_suggestions: list[str] = Field(default_factory=list)
    ai_used: bool = False
    ai_notice: str | None = None
    deterministic_result: dict | None = None


class TruthTableResponse(BaseModel):
    expression: str
    variables: list[str]
    headers: list[str]
    rows: list[list[bool]]
    classification: Literal["Tautology", "Contradiction", "Contingency"]
    equivalent_to_comparison: bool | None = None
    entailment_valid: bool | None = None
    contrapositive: str | None = None
    converse: str | None = None
    inverse: str | None = None
    verification: VerificationInfo = Field(default_factory=VerificationInfo)


class SequenceCandidate(BaseModel):
    rule_name: str
    rule_description: str
    next_terms: list[str]
    formula: str | None = None
    matches_all_terms: bool = True


class SequenceResponse(BaseModel):
    input_terms: list[str]
    is_ambiguous: bool = False
    candidates: list[SequenceCandidate]
    verification: VerificationInfo = Field(default_factory=VerificationInfo)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    ai_configured: bool
    ai_provider: str
    ai_model: str
    math_engine: str = "SymPy"
