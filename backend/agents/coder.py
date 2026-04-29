"""Coder Agent — generates code from a plan."""

from __future__ import annotations

from backend.agents.base_agent import BaseAgent


class CoderAgent(BaseAgent):
    name = "coder"
    system_prompt = (
        "You are the Coder Agent in an AI coding assistant. "
        "Given a plan and context, write clean, production-ready code. "
        "Rules:\n"
        "- Use clear variable names and proper structure\n"
        "- Include necessary imports\n"
        "- Add brief docstrings to functions\n"
        "- Handle errors gracefully\n"
        "- If creating multiple files, wrap each in a code block with the filename "
        "as a comment on the first line: # filename: path/to/file.py\n"
        "- Include a requirements.txt if external packages are needed\n\n"
        "Output working, runnable code."
    )

    async def code(self, plan: str, context: str = "") -> str:
        return await self.run(
            f"Implement the following plan:\n\n{plan}",
            context,
        )
