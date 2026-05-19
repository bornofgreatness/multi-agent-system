from __future__ import annotations

from multi_agent_system.llm import LLMClient
from multi_agent_system.models import PlanStep, StepResult

EXECUTOR_SYSTEM = """You are the Executor agent in a multi-agent system.
Complete the assigned step thoroughly. Be concrete and specific.
Prior step outputs may be provided as context — build on them, do not repeat blindly.
Return plain text (markdown allowed). Do not wrap in JSON.
"""


class ExecutorAgent:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def execute(
        self,
        goal: str,
        step: PlanStep,
        prior_outputs: list[str],
        revision_feedback: str = "",
    ) -> StepResult:
        user = (
            f"Overall goal:\n{goal}\n\n"
            f"step_id: {step.id}\n"
            f"Step:\n{step.description}\n\n"
            f"Success criteria (for your awareness):\n{step.success_criteria}\n"
        )
        if prior_outputs:
            user += "\nPrior step outputs:\n" + "\n---\n".join(prior_outputs) + "\n"
        if revision_feedback:
            user += f"\nEvaluator feedback to address:\n{revision_feedback}\n"

        output = self._llm.complete(EXECUTOR_SYSTEM, user)
        return StepResult(step_id=step.id, output=output.strip())
