"""Terminal command execution tool."""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from pathlib import Path

from backend.config import settings

logger = logging.getLogger("jarvis.tools.terminal")


@dataclass
class CommandResult:
    success: bool
    output: str
    return_code: int


async def run_command(
    command: str,
    cwd: str | None = None,
    timeout: int | None = None,
) -> CommandResult:
    """Execute a shell command in the workspace and return the result."""
    work_dir = cwd or settings.coding.workspace_dir
    max_time = timeout or settings.coding.execution_timeout

    Path(work_dir).mkdir(parents=True, exist_ok=True)

    logger.info("Terminal: %s (cwd=%s)", command[:100], work_dir)

    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=work_dir,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        stdout_bytes, _ = await asyncio.wait_for(proc.communicate(), timeout=max_time)
        output = stdout_bytes.decode(errors="replace") if stdout_bytes else ""
        rc = proc.returncode or 0
        logger.info("Terminal exit=%d output=%d bytes", rc, len(output))
        return CommandResult(success=rc == 0, output=output, return_code=rc)
    except asyncio.TimeoutError:
        proc.kill()  # type: ignore[union-attr]
        return CommandResult(success=False, output=f"Timed out after {max_time}s", return_code=-1)
    except Exception as exc:
        logger.exception("Terminal error")
        return CommandResult(success=False, output=str(exc), return_code=-1)
