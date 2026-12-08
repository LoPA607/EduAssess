
"""Typed data structures shared by EduAssess agents."""
from dataclasses import dataclass, asdict
from typing import Any

@dataclass
class CriterionResult:
    criterion: str
    max_marks: float
    awarded_marks: float
    evidence: str
    rationale: str
    confidence: float = 0.7

@dataclass
class AgentResult:
    agent_name: str
    summary: str
    criteria: list[dict[str, Any]]
    flags: list[str]
    confidence: float
    raw: dict[str, Any] | None = None

@dataclass
class AssessmentResult:
    question: str
    total_marks: float
    awarded_marks: float
    percentage: float
    criterion_results: list[dict[str, Any]]
    strengths: list[str]
    improvements: list[str]
    personalized_feedback: str
    confidence: float
    flags: list[str]
    agent_results: list[dict[str, Any]]
    latency_seconds: float
    mode: str

    def to_dict(self):
        return asdict(self)
