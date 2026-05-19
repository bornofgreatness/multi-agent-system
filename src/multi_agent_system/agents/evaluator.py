from __future__ import annotations

from multi_agent_system.llm import LLMClient, extract_json
from multi_agent_system.models import EvaluationVerdict, PlanStep, StepResult

EVALUATOR_SYSTEM = """You are the Evaluator agent in a multi-agent system.
Judge whether the Executor's output satisfies the step's success_criteria.
Be strict but fair. Score from 0.0 to 1.0. Set should_replan true only if the
whole approach seems wrong (not for minor fixable gaps).

Respond with ONLY valid JSON:
{
  "passed": true,
  "score": 0.9,
  "feedback": "specific gaps or praise",
  "should_replan": false
}
"""


class EvaluatorAgent:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def evaluate(
        self,
        goal: str,
        step: PlanStep,
        result: StepResult,
    ) -> EvaluationVerdict:
        user = (
            f"Overall goal:\n{goal}\n\n"
            f"Step:\n{step.description}\n\n"
            f"Success criteria:\n{step.success_criteria}\n\n"
            f"Executor output:\n{result.output}\n"
        )
        raw = self._llm.complete(EVALUATOR_SYSTEM, user)
        data = extract_json(raw)
        return EvaluationVerdict.model_validate(data)
