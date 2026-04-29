"""Multi-file project generation from LLM responses."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from backend.config import settings

logger = logging.getLogger("jarvis.generator")

_FILE_PATTERN = re.compile(
    r"```[\w]*\n# filename:\s*(.+?)\n(.*?)```",
    re.DOTALL,
)


class ProjectGenerator:
    """Parse LLM output to create a multi-file project on disk."""

    def __init__(self, workspace: str | None = None) -> None:
        self._workspace = Path(workspace or settings.coding.workspace_dir)
        self._workspace.mkdir(parents=True, exist_ok=True)

    def write_from_response(self, response: str) -> list[str]:
        """Extract file blocks from the LLM response and write them to disk.

        Returns a list of absolute file paths that were created or updated.
        """
        files_written: list[str] = []

        for match in _FILE_PATTERN.finditer(response):
            rel_path = match.group(1).strip()
            content = match.group(2)
            full_path = self._workspace / rel_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding="utf-8")
            files_written.append(str(full_path))
            logger.info("Wrote %s (%d chars)", full_path, len(content))

        if not files_written:
            single = self._extract_single_block(response)
            if single:
                dest = self._workspace / "main.py"
                dest.write_text(single, encoding="utf-8")
                files_written.append(str(dest))
                logger.info("Wrote single block to %s", dest)

        return files_written

    @staticmethod
    def _extract_single_block(text: str) -> str | None:
        """Fall back: extract a lone fenced code block."""
        match = re.search(r"```(?:python)?\n(.*?)```", text, re.DOTALL)
        return match.group(1) if match else None
