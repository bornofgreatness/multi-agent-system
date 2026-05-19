from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"


class PlanStep(BaseModel):
    id: str
    description: str
    success_criteria: str


class Plan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(default_factory=list)
    notes: str = ""


class StepResult(BaseModel):
    step_id: str
    output: str
    artifacts: dict[str, Any] = Field(default_factory=dict)


class EvaluationVerdict(BaseModel):
    passed: bool
    score: float = Field(ge=0.0, le=1.0)
    feedback: str
    should_replan: bool = False


class StepRecord(BaseModel):
    step: PlanStep
    status: StepStatus = StepStatus.PENDING
    result: StepResult | None = None
    evaluation: EvaluationVerdict | None = None
    attempts: int = 0


class RunReport(BaseModel):
    goal: str
    plan: Plan
    steps: list[StepRecord]
    success: bool
    summary: str
