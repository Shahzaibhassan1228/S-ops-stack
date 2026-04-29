"""FastAPI application entry-point with WebSocket support."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.memory.vector_store import VectorMemory
from backend.websocket_handler import router as ws_router

logger = logging.getLogger("jarvis")

vector_memory: VectorMemory | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize and tear-down shared resources."""
    global vector_memory
    logging.basicConfig(
        level=getattr(logging, settings.server.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(name)-18s | %(levelname)-7s | %(message)s",
    )
    logger.info("Starting Jarvis AI Assistant …")

    workspace = Path(settings.coding.workspace_dir)
    workspace.mkdir(parents=True, exist_ok=True)

    data_dir = Path(settings.memory.faiss_index_path).parent
    data_dir.mkdir(parents=True, exist_ok=True)

    vector_memory = VectorMemory(
        index_path=settings.memory.faiss_index_path,
        model_name=settings.memory.embedding_model,
    )
    logger.info("Vector memory initialised")

    yield

    if vector_memory is not None:
        vector_memory.save()
        logger.info("Vector memory saved")
    logger.info("Jarvis shut down cleanly.")


app = FastAPI(
    title="Jarvis AI Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ws_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# Serve frontend build if available — must be last so API routes take priority
_frontend_build = Path(__file__).resolve().parent.parent / "frontend" / "build"
if _frontend_build.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_build), html=True), name="frontend")
