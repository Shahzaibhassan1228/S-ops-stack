"""Text-to-Speech using Edge-TTS (default) or ElevenLabs."""

from __future__ import annotations

import io
import logging

import edge_tts

from backend.config import settings

logger = logging.getLogger("jarvis.tts")


class TextToSpeech:
    """Async TTS engine with Edge-TTS and optional ElevenLabs support."""

    async def synthesize(self, text: str) -> bytes | None:
        """Return MP3/WAV audio bytes for the given text."""
        if not text.strip():
            return None

        engine = settings.voice.tts_engine.lower()
        if engine == "elevenlabs" and settings.voice.elevenlabs_api_key:
            return await self._elevenlabs(text)
        return await self._edge_tts(text)

    async def _edge_tts(self, text: str) -> bytes | None:
        """Synthesize using Microsoft Edge-TTS (free, no API key)."""
        try:
            communicate = edge_tts.Communicate(text, settings.voice.edge_tts_voice)
            buf = io.BytesIO()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buf.write(chunk["data"])
            audio = buf.getvalue()
            logger.info("Edge-TTS produced %d bytes", len(audio))
            return audio if audio else None
        except Exception:
            logger.exception("Edge-TTS synthesis failed")
            return None

    async def _elevenlabs(self, text: str) -> bytes | None:
        """Synthesize using the ElevenLabs REST API."""
        try:
            import httpx

            url = (
                f"https://api.elevenlabs.io/v1/text-to-speech/"
                f"{settings.voice.elevenlabs_voice_id}"
            )
            headers = {
                "xi-api-key": settings.voice.elevenlabs_api_key,
                "Content-Type": "application/json",
            }
            payload = {
                "text": text,
                "model_id": "eleven_monolingual_v1",
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
            }
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                audio = resp.content
                logger.info("ElevenLabs produced %d bytes", len(audio))
                return audio
        except Exception:
            logger.exception("ElevenLabs failed – falling back to Edge-TTS")
            return await self._edge_tts(text)
