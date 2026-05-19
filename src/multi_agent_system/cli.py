from __future__ import annotations

import argparse
import json
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from multi_agent_system.orchestrator import Orchestrator


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Run a goal through Planner → Executor → Evaluator agents.",
    )
    parser.add_argument("goal", nargs="?", help="What the multi-agent system should accomplish")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full RunReport as JSON",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=3,
        help="Max executor retries per step after evaluator failure",
    )
    args = parser.parse_args(argv)

    goal = args.goal or input("Goal: ").strip()
    if not goal:
        print("Error: goal is required", file=sys.stderr)
        return 1

    report = Orchestrator(max_step_attempts=args.max_attempts).run(goal)

    if args.json:
        print(report.model_dump_json(indent=2))
        return 0 if report.success else 1

    console = Console()
    console.print(Panel(report.goal, title="Goal", border_style="cyan"))
    console.print(Panel(report.plan.notes or "(no notes)", title="Plan", border_style="blue"))

    table = Table(title="Steps")
    table.add_column("ID")
    table.add_column("Status")
    table.add_column("Score")
    table.add_column("Attempts")
    for rec in report.steps:
        score = ""
        if rec.evaluation:
            score = f"{rec.evaluation.score:.2f}"
        table.add_row(rec.step.id, rec.status.value, score, str(rec.attempts))
    console.print(table)

    for rec in report.steps:
        if rec.result:
            console.print(Panel(rec.result.output[:1200], title=f"Output: {rec.step.id}"))
        if rec.evaluation and not rec.evaluation.passed:
            console.print(
                Panel(rec.evaluation.feedback, title=f"Feedback: {rec.step.id}", border_style="red")
            )

    status = "[green]SUCCESS[/green]" if report.success else "[red]FAILED[/red]"
    console.print(f"\n{status}: {report.summary}")
    return 0 if report.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
