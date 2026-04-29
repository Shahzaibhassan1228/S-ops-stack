"""Centralized configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

_ROOT = Path(__file__).resolve().parent.parent


class LLMConfig(BaseModel):
    api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    model: str = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o"))
    base_url: str = Field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    )


class VoiceConfig(BaseModel):
    tts_engine: str = Field(default_factory=lambda: os.getenv("TTS_ENGINE", "edge-tts"))
    edge_tts_voice: str = Field(
        default_factory=lambda: os.getenv("EDGE_TTS_VOICE", "en-US-AriaNeural")
    )
    elevenlabs_api_key: str = Field(default_factory=lambda: os.getenv("ELEVENLABS_API_KEY", ""))
    elevenlabs_voice_id: str = Field(
        default_factory=lambda: os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    )
    whisper_model: str = Field(default_factory=lambda: os.getenv("WHISPER_MODEL", "base"))
    vad_aggressiveness: int = Field(
        default_factory=lambda: int(os.getenv("VAD_AGGRESSIVENESS", "2"))
    )


class MemoryConfig(BaseModel):
    faiss_index_path: str = Field(
        default_factory=lambda: os.getenv("FAISS_INDEX_PATH", str(_ROOT / "data" / "faiss_index"))
    )
    embedding_model: str = Field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    )


class CodingConfig(BaseModel):
    max_fix_retries: int = Field(
        default_factory=lambda: int(os.getenv("MAX_FIX_RETRIES", "3"))
    )
    execution_timeout: int = Field(
        default_factory=lambda: int(os.getenv("CODE_EXECUTION_TIMEOUT", "30"))
    )
    workspace_dir: str = Field(
        default_factory=lambda: os.getenv("WORKSPACE_DIR", str(_ROOT / "workspace"))
    )


class ServerConfig(BaseModel):
    host: str = Field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))
    port: int = Field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    log_level: str = Field(default_factory=lambda: os.getenv("LOG_LEVEL", "info"))


class Settings(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    coding: CodingConfig = Field(default_factory=CodingConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)


settings = Settings()
