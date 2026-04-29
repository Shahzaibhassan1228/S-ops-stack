"""Voice Activity Detection using WebRTC VAD."""

from __future__ import annotations

import logging
import struct

import webrtcvad

logger = logging.getLogger("jarvis.vad")

# WebRTC VAD only supports 10, 20, or 30 ms frames at 8000, 16000, 32000, or 48000 Hz.
_SUPPORTED_RATES = {8000, 16000, 32000, 48000}
_FRAME_DURATION_MS = 30


class VoiceActivityDetector:
    """Wraps WebRTC VAD for real-time speech detection."""

    def __init__(self, aggressiveness: int = 2) -> None:
        self._vad = webrtcvad.Vad(aggressiveness)
        self._ring: list[bool] = []
        self._ring_size = 8
        self._speech_threshold = 0.6

    def process_chunk(self, audio: bytes, sample_rate: int = 16000) -> bool:
        """Return *True* if the chunk is classified as speech.

        The audio must be 16-bit mono PCM.  Frames are sliced to 30 ms
        windows internally so callers can send arbitrary-length buffers.
        """
        if sample_rate not in _SUPPORTED_RATES:
            logger.warning("Unsupported sample rate %d – skipping VAD", sample_rate)
            return False

        frame_bytes = 2 * sample_rate * _FRAME_DURATION_MS // 1000
        speech_frames = 0
        total_frames = 0

        for offset in range(0, len(audio) - frame_bytes + 1, frame_bytes):
            frame = audio[offset : offset + frame_bytes]
            if len(frame) < frame_bytes:
                break
            try:
                if self._vad.is_speech(frame, sample_rate):
                    speech_frames += 1
            except Exception:
                pass
            total_frames += 1

        if total_frames == 0:
            return False

        is_speech = speech_frames / total_frames > 0.5
        self._ring.append(is_speech)
        if len(self._ring) > self._ring_size:
            self._ring.pop(0)

        return sum(self._ring) / len(self._ring) >= self._speech_threshold

    @staticmethod
    def pcm_rms(audio: bytes) -> float:
        """Compute RMS energy of 16-bit PCM audio."""
        if len(audio) < 2:
            return 0.0
        n_samples = len(audio) // 2
        samples = struct.unpack(f"<{n_samples}h", audio[: n_samples * 2])
        return (sum(s * s for s in samples) / n_samples) ** 0.5
