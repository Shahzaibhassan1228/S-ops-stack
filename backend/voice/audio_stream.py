"""Audio streaming utilities for real-time microphone capture."""

from __future__ import annotations

import base64
import logging
from typing import Any, Callable

logger = logging.getLogger("jarvis.audio_stream")

SAMPLE_RATE = 16000
CHUNK_DURATION_MS = 30
CHUNK_SAMPLES = SAMPLE_RATE * CHUNK_DURATION_MS // 1000
CHUNK_BYTES = CHUNK_SAMPLES * 2  # 16-bit mono


class AudioStreamProcessor:
    """Buffer and process incoming audio frames from the client WebSocket."""

    def __init__(self, on_speech_end: Callable[[bytes, int], Any] | None = None) -> None:
        self._buffer = bytearray()
        self._on_speech_end = on_speech_end
        self._silence_frames = 0
        self._silence_threshold = 15  # ~450 ms of silence to trigger end

    async def feed(self, audio_b64: str, sample_rate: int = SAMPLE_RATE) -> None:
        """Decode a base64 audio chunk and accumulate it."""
        data = base64.b64decode(audio_b64)
        self._buffer.extend(data)

    def clear(self) -> bytes:
        """Return accumulated audio and clear the buffer."""
        data = bytes(self._buffer)
        self._buffer.clear()
        self._silence_frames = 0
        return data

    @property
    def duration_seconds(self) -> float:
        return len(self._buffer) / (SAMPLE_RATE * 2)

    @property
    def has_audio(self) -> bool:
        return len(self._buffer) > CHUNK_BYTES
