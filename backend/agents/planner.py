"""Planner Agent — breaks tasks into actionable steps."""

from __future__ import annotations

from backend.agents.base_agent import BaseAgent


class PlannerAgent(BaseAgent):
    name = "planner"
    system_prompt = (
        "You are the Planner Agent in an AI coding assistant. "
        "Your job is to take a user request and produce a clear, numbered plan "
        "of steps needed to implement it. Each step should be specific and actionable. "
        "Consider:\n"
        "- What files need to be created or modified\n"
        "- What dependencies are required\n"
        "- The order of operations\n"
        "- Edge cases and error handling\n\n"
        "Output a concise numbered list of steps. "
        "If the request is a simple question (not a coding task), just answer it directly."
    )

    async def plan(self, request: str, context: str = "") -> str:
        return await self.run(request, context)
