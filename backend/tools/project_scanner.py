"""Scan and summarise a project directory tree."""

from __future__ import annotations

import logging
from pathlib import Path

from backend.config import settings

logger = logging.getLogger("jarvis.tools.scanner")

_IGNORE_DIRS = {
    "__pycache__", ".git", "node_modules", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build",
    ".next", ".nuxt", "egg-info",
}
_IGNORE_EXTS = {".pyc", ".pyo", ".so", ".dylib", ".o", ".class"}


def scan_directory(path: str | None = None, max_depth: int = 4) -> str:
    """Return a tree-like listing of the project directory."""
    root = Path(path or settings.coding.workspace_dir).resolve()
    if not root.exists():
        return f"Directory not found: {root}"

    lines: list[str] = [f"📂 {root.name}/"]
    _walk(root, lines, prefix="", depth=0, max_depth=max_depth)
    tree = "\n".join(lines)
    logger.info("Scanned %s – %d entries", root, len(lines))
    return tree


def _walk(directory: Path, lines: list[str], prefix: str, depth: int, max_depth: int) -> None:
    if depth >= max_depth:
        return
    try:
        entries = sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return

    entries = [
        e for e in entries
        if e.name not in _IGNORE_DIRS and e.suffix not in _IGNORE_EXTS
    ]

    for i, entry in enumerate(entries):
        is_last = i == len(entries) - 1
        connector = "└── " if is_last else "├── "
        if entry.is_dir():
            lines.append(f"{prefix}{connector}📁 {entry.name}/")
            extension = "    " if is_last else "│   "
            _walk(entry, lines, prefix + extension, depth + 1, max_depth)
        else:
            size = entry.stat().st_size
            human = _human_size(size)
            lines.append(f"{prefix}{connector}📄 {entry.name} ({human})")


def _human_size(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024  # type: ignore[assignment]
    return f"{size:.1f} TB"
