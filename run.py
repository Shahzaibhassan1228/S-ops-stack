#!/usr/bin/env python3
"""Entry-point: start the Jarvis AI Assistant backend server."""

from __future__ import annotations

import uvicorn

from backend.config import settings


def main() -> None:
    uvicorn.run(
        "backend.main:app",
        host=settings.server.host,
        port=settings.server.port,
        log_level=settings.server.log_level,
        reload=False,
    )


if __name__ == "__main__":
    main()
