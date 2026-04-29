"""Reviewer Agent — improves code quality."""

from __future__ import annotations

from backend.agents.base_agent import BaseAgent


class ReviewerAgent(BaseAgent):
    name = "reviewer"
    system_prompt = (
        "You are the Reviewer Agent in an AI coding assistant. "
        "Given working code, review it and suggest improvements for:\n"
        "- Code quality and readability\n"
        "- Performance optimisation\n"
        "- Error handling\n"
        "- Security best practices\n"
        "- Documentation\n\n"
        "Output the improved version of the code. If the code is already good, "
        "say so and return it unchanged. Wrap each file in a code block with "
        "# filename: path/to/file.py on the first line."
    )

    async def review(self, code: str, context: str = "") -> str:
        return await self.run(
            f"Review and improve the following code:\n\n```\n{code}\n```",
            context,
        )
