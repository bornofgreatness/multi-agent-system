from __future__ import annotations

from multi_agent_system.llm import LLMClient, extract_json
from multi_agent_system.models import Plan, PlanStep

PLANNER_SYSTEM = """You are the Planner agent in a multi-agent system.
Decompose the user's goal into 2-6 ordered, actionable steps.
Each step must have a clear success_criteria string the Evaluator can verify.

Respond with ONLY valid JSON:
{
  "notes": "brief planning rationale",
  "steps": [
    {
      "id": "step-1",
      "description": "what to do",
      "success_criteria": "how to know it is done"
    }
  ]
}
"""


class PlannerAgent:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def create_plan(self, goal: str, context: str = "") -> Plan:
        user = f"Goal:\n{goal}\n"
        if context:
            user += f"\nContext from prior attempts:\n{context}\n"
        raw = self._llm.complete(PLANNER_SYSTEM, user)
        data = extract_json(raw)
        steps = [PlanStep.model_validate(s) for s in data.get("steps", [])]
        if not steps:
            raise ValueError("Planner returned no steps")
        return Plan(goal=goal, steps=steps, notes=data.get("notes", ""))
