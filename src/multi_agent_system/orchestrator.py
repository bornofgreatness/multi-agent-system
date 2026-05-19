from __future__ import annotations

from multi_agent_system.agents import EvaluatorAgent, ExecutorAgent, PlannerAgent
from multi_agent_system.llm import LLMClient, create_llm
from multi_agent_system.models import (
    Plan,
    RunReport,
    StepRecord,
    StepStatus,
)


class Orchestrator:
    """Coordinates Planner → Executor → Evaluator with retries and optional replan."""

    def __init__(
        self,
        llm: LLMClient | None = None,
        max_step_attempts: int = 3,
        max_replans: int = 2,
    ) -> None:
        self._llm = llm or create_llm()
        self._planner = PlannerAgent(self._llm)
        self._executor = ExecutorAgent(self._llm)
        self._evaluator = EvaluatorAgent(self._llm)
        self._max_step_attempts = max_step_attempts
        self._max_replans = max_replans

    def run(self, goal: str) -> RunReport:
        context = ""
        plan: Plan | None = None
        records: list[StepRecord] = []

        for _replan in range(self._max_replans + 1):
            plan = self._planner.create_plan(goal, context=context)
            records = [StepRecord(step=s) for s in plan.steps]
            failed_hard = False

            for idx, record in enumerate(records):
                prior = [
                    r.result.output
                    for r in records[:idx]
                    if r.result is not None
                ]
                feedback = ""
                record.status = StepStatus.IN_PROGRESS

                for attempt in range(1, self._max_step_attempts + 1):
                    record.attempts = attempt
                    record.result = self._executor.execute(
                        goal,
                        record.step,
                        prior,
                        revision_feedback=feedback,
                    )
                    record.evaluation = self._evaluator.evaluate(
                        goal,
                        record.step,
                        record.result,
                    )

                    if record.evaluation.passed:
                        record.status = StepStatus.PASSED
                        break

                    feedback = record.evaluation.feedback
                    record.status = StepStatus.FAILED

                if record.status != StepStatus.PASSED:
                    if record.evaluation and record.evaluation.should_replan:
                        context = self._build_replan_context(plan, records)
                        failed_hard = True
                        break
                    return self._report(goal, plan, records, success=False)

            if not failed_hard:
                return self._report(goal, plan, records, success=True)

        return self._report(goal, plan, records, success=False)

    def _build_replan_context(self, plan: Plan, records: list[StepRecord]) -> str:
        lines = [f"Previous plan notes: {plan.notes}"]
        for r in records:
            lines.append(f"- {r.step.id}: {r.status.value}")
            if r.evaluation:
                lines.append(f"  Evaluator: {r.evaluation.feedback}")
        return "\n".join(lines)

    def _report(
        self,
        goal: str,
        plan: Plan,
        records: list[StepRecord],
        success: bool,
    ) -> RunReport:
        passed = sum(1 for r in records if r.status == StepStatus.PASSED)
        summary = (
            f"Completed {passed}/{len(records)} steps."
            if success
            else f"Stopped after {passed}/{len(records)} steps; see evaluator feedback."
        )
        return RunReport(
            goal=goal,
            plan=plan,
            steps=records,
            success=success,
            summary=summary,
        )
