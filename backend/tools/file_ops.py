"""File read / write / edit operations for the workspace."""

from __future__ import annotations

import logging
from pathlib import Path

from backend.config import settings

logger = logging.getLogger("jarvis.tools.file")


def _ensure_workspace(path: str) -> Path:
    """Resolve and validate that a path is inside the workspace."""
    ws = Path(settings.coding.workspace_dir).resolve()
    target = (ws / path).resolve()
    if not str(target).startswith(str(ws)):
        raise PermissionError(f"Path {path} escapes the workspace")
    return target


def read_file(path: str) -> str:
    """Read a file from the workspace."""
    target = _ensure_workspace(path)
    if not target.exists():
        raise FileNotFoundError(f"{path} does not exist")
    return target.read_text(encoding="utf-8")


def write_file(path: str, content: str) -> str:
    """Write content to a file, creating directories as needed."""
    target = _ensure_workspace(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    logger.info("Wrote %d chars → %s", len(content), target)
    return str(target)


def edit_file(path: str, old: str, new: str) -> str:
    """Replace the first occurrence of *old* with *new* in the file."""
    target = _ensure_workspace(path)
    text = target.read_text(encoding="utf-8")
    if old not in text:
        raise ValueError(f"'{old[:40]}…' not found in {path}")
    text = text.replace(old, new, 1)
    target.write_text(text, encoding="utf-8")
    logger.info("Edited %s (replaced %d chars)", target, len(old))
    return str(target)


def delete_file(path: str) -> str:
    """Delete a file from the workspace."""
    target = _ensure_workspace(path)
    if target.is_dir():
        import shutil
        shutil.rmtree(target)
    else:
        target.unlink(missing_ok=True)
    logger.info("Deleted %s", target)
    return str(target)


def list_files(path: str = ".") -> list[str]:
    """List files and directories at the given workspace path."""
    target = _ensure_workspace(path)
    if not target.exists():
        return []
    entries: list[str] = []
    for item in sorted(target.iterdir()):
        prefix = "📁 " if item.is_dir() else "📄 "
        entries.append(prefix + item.name)
    return entries
