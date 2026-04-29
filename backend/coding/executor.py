"""Safe subprocess execution for generated code."""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("jarvis.executor")


@dataclass
class ExecutionResult:
    """Result of a code execution."""

    success: bool
    stdout: str = ""
    stderr: str = ""
    return_code: int = -1


class CodeExecutor:
    """Execute Python scripts in a sandboxed workspace directory."""

    def __init__(self, timeout: int = 30, workspace: str = "./workspace") -> None:
        self._timeout = timeout
        self._workspace = Path(workspace)
        self._workspace.mkdir(parents=True, exist_ok=True)

    async def run_file(self, filepath: str) -> ExecutionResult:
        """Run a Python file and capture output."""
        path = Path(filepath)
        if not path.exists():
            return ExecutionResult(success=False, stderr=f"File not found: {filepath}")

        if not str(path.resolve()).startswith(str(self._workspace.resolve())):
            return ExecutionResult(
                success=False,
                stderr="Execution restricted to workspace directory",
            )

        logger.info("Executing %s (timeout=%ds)", filepath, self._timeout)
        try:
            proc = await asyncio.create_subprocess_exec(
                "python3",
                str(path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(path.parent),
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self._timeout
            )
            rc = proc.returncode or 0
            result = ExecutionResult(
                success=rc == 0,
                stdout=stdout.decode(errors="replace"),
                stderr=stderr.decode(errors="replace"),
                return_code=rc,
            )
            logger.info("Exit code %d | stdout=%d bytes | stderr=%d bytes",
                        rc, len(result.stdout), len(result.stderr))
            return result
        except asyncio.TimeoutError:
            logger.warning("Execution timed out after %ds", self._timeout)
            proc.kill()  # type: ignore[union-attr]
            return ExecutionResult(
                success=False,
                stderr=f"Execution timed out after {self._timeout}s",
            )
        except Exception as exc:
            logger.exception("Execution error")
            return ExecutionResult(success=False, stderr=str(exc))

    async def run_command(self, command: str, cwd: str | None = None) -> ExecutionResult:
        """Run a shell command in the workspace."""
        work_dir = cwd or str(self._workspace)
        logger.info("Running command: %s", command[:120])
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=work_dir,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self._timeout
            )
            rc = proc.returncode or 0
            return ExecutionResult(
                success=rc == 0,
                stdout=stdout.decode(errors="replace"),
                stderr=stderr.decode(errors="replace"),
                return_code=rc,
            )
        except asyncio.TimeoutError:
            proc.kill()  # type: ignore[union-attr]
            return ExecutionResult(
                success=False,
                stderr=f"Command timed out after {self._timeout}s",
            )
        except Exception as exc:
            return ExecutionResult(success=False, stderr=str(exc))
