"""Speech-to-Text using faster-whisper."""

from __future__ import annotations

import io
import logging
import wave

from faster_whisper import WhisperModel

logger = logging.getLogger("jarvis.stt")


class SpeechToText:
    """Transcribe raw PCM audio using faster-whisper."""

    def __init__(self, model_size: str = "base", device: str = "cpu") -> None:
        logger.info("Loading Whisper model '%s' on %s …", model_size, device)
        self._model = WhisperModel(model_size, device=device, compute_type="int8")
        logger.info("Whisper model ready")

    def transcribe(self, pcm_audio: bytes, sample_rate: int = 16000) -> str:
        """Convert 16-bit mono PCM bytes to text."""
        wav_buffer = self._pcm_to_wav(pcm_audio, sample_rate)
        segments, info = self._model.transcribe(
            wav_buffer,
            beam_size=5,
            language="en",
            vad_filter=True,
        )
        text = " ".join(seg.text.strip() for seg in segments)
        logger.info("Transcribed (%s): %s", f"{info.duration:.1f}s", text[:120])
        return text

    @staticmethod
    def _pcm_to_wav(pcm: bytes, sample_rate: int) -> io.BytesIO:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm)
        buf.seek(0)
        return buf
