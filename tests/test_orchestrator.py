import os

os.environ["MOCK_LLM"] = "1"

from multi_agent_system.orchestrator import Orchestrator


def test_mock_run_succeeds():
    report = Orchestrator().run("Build a small multi-agent demo")
    assert report.success
    assert len(report.steps) == 3
    assert all(s.status.value == "passed" for s in report.steps)


def test_plan_has_steps():
    report = Orchestrator().run("Ship an MVP")
    assert report.plan.goal == "Ship an MVP"
    assert report.plan.steps[0].id == "step-1"
