"""Debugger Agent — analyses errors and produces fixes."""

from __future__ import annotations

from backend.agents.base_agent import BaseAgent


class DebuggerAgent(BaseAgent):
    name = "debugger"
    system_prompt = (
        "You are the Debugger Agent in an AI coding assistant. "
        "Given code and an error message / traceback, you must:\n"
        "1. Identify the root cause\n"
        "2. Explain the issue briefly\n"
        "3. Provide the corrected code\n\n"
        "When outputting fixed code, include the COMPLETE file content so it can "
        "directly replace the original. Wrap each file in a code block with "
        "# filename: path/to/file.py on the first line."
    )

    async def debug(self, code: str, error: str, context: str = "") -> str:
        return await self.run(
            f"The following code produced an error.\n\n"
            f"**Code:**\n```\n{code}\n```\n\n"
            f"**Error:**\n```\n{error}\n```\n\n"
            f"Fix the code.",
            context,
        )
