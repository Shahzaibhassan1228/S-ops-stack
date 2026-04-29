"""Orchestrator — drives the plan → code → run → fix → improve loop."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from backend.agents.coder import CoderAgent
from backend.agents.debugger import DebuggerAgent
from backend.agents.planner import PlannerAgent
from backend.agents.reviewer import ReviewerAgent
from backend.coding.executor import CodeExecutor
from backend.coding.generator import ProjectGenerator
from backend.config import settings

if TYPE_CHECKING:
    from backend.memory.vector_store import VectorMemory

logger = logging.getLogger("jarvis.orchestrator")


@dataclass
class OrchestratorResponse:
    """Structured response returned to the WebSocket handler."""

    text: str = ""
    logs: list[str] = field(default_factory=list)
    code: str = ""
    files: list[str] = field(default_factory=list)


class AgentOrchestrator:
    """Coordinate agents in a loop: plan → code → execute → debug → review."""

    def __init__(self) -> None:
        self.planner = PlannerAgent()
        self.coder = CoderAgent()
        self.debugger = DebuggerAgent()
        self.reviewer = ReviewerAgent()
        self.executor = CodeExecutor(
            timeout=settings.coding.execution_timeout,
            workspace=settings.coding.workspace_dir,
        )
        self.generator = ProjectGenerator(workspace=settings.coding.workspace_dir)

    async def process(
        self,
        user_input: str,
        memory: VectorMemory | None = None,
    ) -> OrchestratorResponse:
        """Run the full agent pipeline and return a structured response."""
        resp = OrchestratorResponse()
        logs: list[str] = []

        context = ""
        if memory is not None:
            hits = memory.search(user_input, top_k=3)
            if hits:
                context = "\n---\n".join(hits)

        is_coding_request = self._looks_like_coding(user_input)

        if not is_coding_request:
            answer = await self.planner.plan(user_input, context)
            resp.text = answer
            return resp

        # ── Step 1: Plan ──
        logs.append("🗓  Planning …")
        plan = await self.planner.plan(user_input, context)
        logs.append(f"Plan:\n{plan}")

        # ── Step 2: Code ──
        logs.append("💻  Coding …")
        code = await self.coder.code(plan, context)
        logs.append("Code generated")

        # ── Step 3: Write files ──
        written = self.generator.write_from_response(code)
        resp.files = written
        if written:
            logs.append(f"Written files: {', '.join(written)}")

        # ── Step 4: Execute & Debug Loop ──
        main_file = self._find_main_file(written, code)
        if main_file:
            for attempt in range(1, settings.coding.max_fix_retries + 1):
                logs.append(f"▶  Executing (attempt {attempt}) …")
                result = await self.executor.run_file(main_file)
                if result.success:
                    logs.append(f"✅ Execution succeeded:\n{result.stdout[:500]}")
                    break
                else:
                    error_msg = result.stderr or result.stdout
                    logs.append(f"❌ Error:\n{error_msg[:500]}")

                    if attempt < settings.coding.max_fix_retries:
                        logs.append("🔧  Debugger fixing …")
                        fixed = await self.debugger.debug(code, error_msg, context)
                        fixed_files = self.generator.write_from_response(fixed)
                        if fixed_files:
                            resp.files = list(set(resp.files + fixed_files))
                            code = fixed
                        logs.append("Fix applied, retrying …")

        # ── Step 5: Review ──
        logs.append("🔍  Reviewing …")
        reviewed = await self.reviewer.review(code, context)
        improved_files = self.generator.write_from_response(reviewed)
        if improved_files:
            resp.files = list(set(resp.files + improved_files))
            code = reviewed
        logs.append("Review complete")

        resp.text = self._extract_summary(plan, code)
        resp.code = code
        resp.logs = logs
        return resp

    # ── Helpers ──

    @staticmethod
    def _looks_like_coding(text: str) -> bool:
        coding_keywords = [
            "create", "build", "write", "code", "make", "implement",
            "generate", "develop", "program", "script", "app", "application",
            "function", "class", "api", "website", "page", "component",
            "fix", "debug", "error", "bug", "refactor",
        ]
        lower = text.lower()
        return any(kw in lower for kw in coding_keywords)

    @staticmethod
    def _find_main_file(files: list[str], code: str) -> str | None:
        priority = ["main.py", "app.py", "run.py", "index.py", "server.py"]
        for name in priority:
            for f in files:
                if f.endswith(name):
                    return f
        return files[0] if files else None

    @staticmethod
    def _extract_summary(plan: str, code: str) -> str:
        lines = plan.strip().split("\n")
        summary = lines[0] if lines else "Task completed."
        n_files = len(re.findall(r"# filename:", code))
        if n_files:
            summary += f" Generated {n_files} file(s)."
        return summary
