from __future__ import annotations

import json
import os
import re
from abc import ABC, abstractmethod

from openai import OpenAI


class LLMClient(ABC):
    @abstractmethod
    def complete(self, system: str, user: str) -> str:
        ...


class OpenAILLM(LLMClient):
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._client = OpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("OPENAI_BASE_URL"),
        )

    def complete(self, system: str, user: str) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


class MockLLM(LLMClient):
    """Deterministic responses for demos and tests without an API key."""

    def complete(self, system: str, user: str) -> str:
        role = system.lower()
        if role.startswith("you are the evaluator"):
            return json.dumps(
                {
                    "passed": True,
                    "score": 0.85,
                    "feedback": "Output meets criteria (mock evaluator).",
                    "should_replan": False,
                }
            )
        if role.startswith("you are the planner"):
            return json.dumps(
                {
                    "notes": "Mock plan for demonstration.",
                    "steps": [
                        {
                            "id": "step-1",
                            "description": "Research the goal and list key constraints.",
                            "success_criteria": "Output lists at least three concrete constraints.",
                        },
                        {
                            "id": "step-2",
                            "description": "Draft a minimal solution outline.",
                            "success_criteria": "Outline has sections: approach, risks, next actions.",
                        },
                        {
                            "id": "step-3",
                            "description": "Produce a final recommendation.",
                            "success_criteria": "Recommendation is actionable in one paragraph.",
                        },
                    ],
                }
            )
        if role.startswith("you are the executor"):
            step_id = "unknown"
            match = re.search(r"step[_\s-]?id[:\s]+([^\s\n]+)", user, re.I)
            if match:
                step_id = match.group(1)
            return (
                f"Completed work for {step_id}.\n\n"
                "Constraints:\n"
                "1. Keep scope minimal\n"
                "2. Prefer existing libraries\n"
                "3. Document assumptions\n\n"
                "Approach: iterative delivery with evaluator gates.\n"
                "Risks: API cost, flaky evaluators.\n"
                "Next actions: wire real LLM, add retries.\n\n"
                "Recommendation: ship a thin vertical slice, then harden."
            )
        return '{"passed": true, "score": 1.0, "feedback": "ok", "should_replan": false}'


def create_llm() -> LLMClient:
    if os.getenv("MOCK_LLM", "").strip() in {"1", "true", "yes"}:
        return MockLLM()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return MockLLM()
    return OpenAILLM()


def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("{"):
        return json.loads(text)
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError(f"No JSON object found in LLM response: {text[:200]}")
    return json.loads(match.group(0))
