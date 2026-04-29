"""WebSocket endpoint for real-time voice and chat communication."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.agents.orchestrator import AgentOrchestrator
from backend.config import settings
from backend.voice.stt import SpeechToText
from backend.voice.tts import TextToSpeech
from backend.voice.vad import VoiceActivityDetector

logger = logging.getLogger("jarvis.ws")
router = APIRouter()

EXIT_PHRASES = {"exit", "quit", "stop", "goodbye", "bye"}


class SessionState:
    """Per-connection state."""

    def __init__(self) -> None:
        self.vad = VoiceActivityDetector(aggressiveness=settings.voice.vad_aggressiveness)
        self.stt = SpeechToText(model_size=settings.voice.whisper_model)
        self.tts = TextToSpeech()
        self.orchestrator = AgentOrchestrator()
        self.is_speaking = False
        self.interrupted = False
        self.audio_buffer = bytearray()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    state = SessionState()
    logger.info("Client connected")

    try:
        while True:
            raw = await ws.receive_text()
            msg: dict[str, Any] = json.loads(raw)
            msg_type = msg.get("type", "")

            if msg_type == "audio":
                await _handle_audio(ws, state, msg)
            elif msg_type == "chat":
                await _handle_chat(ws, state, msg.get("text", ""))
            elif msg_type == "interrupt":
                await _handle_interrupt(state)
            elif msg_type == "ping":
                await ws.send_text(json.dumps({"type": "pong"}))
            else:
                await ws.send_text(
                    json.dumps({"type": "error", "message": f"Unknown type: {msg_type}"})
                )
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception:
        logger.exception("WebSocket error")
        await ws.close()


async def _handle_audio(ws: WebSocket, state: SessionState, msg: dict[str, Any]) -> None:
    """Process incoming audio chunk through VAD → STT → LLM → TTS pipeline."""
    audio_bytes = base64.b64decode(msg.get("data", ""))
    sample_rate = msg.get("sample_rate", 16000)

    is_speech = state.vad.process_chunk(audio_bytes, sample_rate)

    if is_speech:
        state.audio_buffer.extend(audio_bytes)
        await ws.send_text(json.dumps({"type": "vad", "speech": True}))
    elif len(state.audio_buffer) > 0:
        await ws.send_text(json.dumps({"type": "vad", "speech": False}))
        audio_data = bytes(state.audio_buffer)
        state.audio_buffer.clear()

        await ws.send_text(json.dumps({"type": "status", "message": "Transcribing…"}))
        transcript = await asyncio.to_thread(state.stt.transcribe, audio_data, sample_rate)

        if transcript.strip():
            await ws.send_text(
                json.dumps({"type": "transcript", "text": transcript})
            )
            await _handle_chat(ws, state, transcript)


async def _handle_chat(ws: WebSocket, state: SessionState, text: str) -> None:
    """Process a text message through the agent pipeline and return voice + text."""
    if not text.strip():
        return

    lower = text.strip().lower()
    if lower in EXIT_PHRASES:
        goodbye = "Goodbye, have a great day."
        await ws.send_text(json.dumps({"type": "response", "text": goodbye}))
        audio = await state.tts.synthesize(goodbye)
        if audio:
            await ws.send_text(
                json.dumps({"type": "audio", "data": base64.b64encode(audio).decode()})
            )
        await ws.send_text(json.dumps({"type": "exit"}))
        await ws.close()
        return

    await ws.send_text(json.dumps({"type": "status", "message": "Thinking…"}))
    state.is_speaking = True
    state.interrupted = False

    from backend.main import vector_memory

    response = await state.orchestrator.process(text, memory=vector_memory)

    if state.interrupted:
        state.is_speaking = False
        return

    await ws.send_text(json.dumps({
        "type": "response",
        "text": response.text,
        "logs": response.logs,
        "code": response.code,
        "files": response.files,
    }))

    if vector_memory is not None:
        vector_memory.add(f"User: {text}\nAssistant: {response.text}")

    tts_text = response.text[:500]
    audio = await state.tts.synthesize(tts_text)
    if audio and not state.interrupted:
        await ws.send_text(
            json.dumps({"type": "audio", "data": base64.b64encode(audio).decode()})
        )

    state.is_speaking = False


async def _handle_interrupt(state: SessionState) -> None:
    """Handle user interruption while AI is speaking."""
    if state.is_speaking:
        state.interrupted = True
        state.is_speaking = False
        logger.info("User interrupted AI speech")
