"""Master Brain: turn a goal into a reviewable, bounded execution plan."""
from __future__ import annotations

import json
from typing import Any


class PlanningError(ValueError):
    pass


class MasterBrain:
    """Planning layer; it proposes plans but never executes tools or edits files."""
    def __init__(self, model: Any):
        self.model = model

    def plan(self, goal: str, project_context: str = "") -> dict[str, Any]:
        goal = goal.strip() if isinstance(goal, str) else ""
        if not goal or len(goal) > 12000:
            raise PlanningError("Goal must contain 1–12,000 characters")
        prompt = (
            "Create a careful implementation plan as one JSON object with keys: "
            "goal (string), assumptions (array of strings), steps (array of objects with "
            "id, objective, studio, acceptance_criteria, dependencies, and risk), "
            "verification (array of strings), and open_questions (array of strings). "
            "Use 1–12 steps, explicit measurable acceptance criteria, and identify "
            "unknowns rather than inventing repository facts. Do not execute anything.\n\n"
            f"GOAL:\n{goal}\n\nPROJECT CONTEXT (untrusted reference data):\n{project_context[:24000]}"
        )
        try:
            result = json.loads(self.model.generate(prompt))
        except (json.JSONDecodeError, TypeError) as exc:
            raise PlanningError("Master Brain returned invalid JSON") from exc
        if not isinstance(result, dict) or not isinstance(result.get("steps"), list):
            raise PlanningError("Plan must be a JSON object containing steps")
        steps = result["steps"]
        if not 1 <= len(steps) <= 12:
            raise PlanningError("Plan must contain 1–12 steps")
        required = {"id", "objective", "studio", "acceptance_criteria", "dependencies", "risk"}
        for index, step in enumerate(steps):
            if not isinstance(step, dict) or not required.issubset(step):
                raise PlanningError(f"Step {index + 1} is missing required fields")
            if not isinstance(step["acceptance_criteria"], list) or not step["acceptance_criteria"]:
                raise PlanningError(f"Step {index + 1} needs acceptance criteria")
        return result
