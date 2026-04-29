"""Git integration: init, add, commit, status, log."""

from __future__ import annotations

import asyncio
import logging

from backend.config import settings

logger = logging.getLogger("jarvis.tools.git")


async def _run_git(args: list[str], cwd: str | None = None) -> tuple[bool, str]:
    """Run a git command and return (success, output)."""
    work_dir = cwd or settings.coding.workspace_dir
    cmd = ["git"] + args
    logger.info("git %s (cwd=%s)", " ".join(args), work_dir)
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=work_dir,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=30)
        output = stdout.decode(errors="replace") if stdout else ""
        ok = proc.returncode == 0
        return ok, output
    except Exception as exc:
        return False, str(exc)


async def git_init(cwd: str | None = None) -> str:
    ok, out = await _run_git(["init"], cwd)
    return out


async def git_status(cwd: str | None = None) -> str:
    ok, out = await _run_git(["status", "--short"], cwd)
    return out


async def git_add(files: str = ".", cwd: str | None = None) -> str:
    ok, out = await _run_git(["add", files], cwd)
    return out


async def git_commit(message: str, cwd: str | None = None) -> str:
    ok, out = await _run_git(["commit", "-m", message], cwd)
    return out


async def git_log(n: int = 10, cwd: str | None = None) -> str:
    ok, out = await _run_git(["log", "--oneline", f"-{n}"], cwd)
    return out
