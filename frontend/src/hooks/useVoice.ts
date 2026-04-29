import { useCallback, useRef, useState } from "react";

const SAMPLE_RATE = 16000;
const CHUNK_MS = 100; // send audio every 100ms

export function useVoice(
  sendMessage: (msg: Record<string, unknown>) => void,
  connected: boolean
) {
  const [isRecording, setIsRecording] = useState(false);
  const mediaStream = useRef<MediaStream | null>(null);
  const processor = useRef<ScriptProcessorNode | null>(null);
  const audioCtx = useRef<AudioContext | null>(null);

  const startRecording = useCallback(async () => {
    if (!connected) return;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: SAMPLE_RATE,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });
      mediaStream.current = stream;

      const ctx = new AudioContext({ sampleRate: SAMPLE_RATE });
      audioCtx.current = ctx;

      const source = ctx.createMediaStreamSource(stream);
      const bufferSize = Math.round((SAMPLE_RATE * CHUNK_MS) / 1000);
      // Use closest power of 2
      const pow2 = Math.pow(2, Math.ceil(Math.log2(bufferSize)));
      const node = ctx.createScriptProcessor(pow2, 1, 1);
      processor.current = node;

      node.onaudioprocess = (e) => {
        const float32 = e.inputBuffer.getChannelData(0);
        const int16 = float32ToInt16(float32);
        const base64 = arrayBufferToBase64(int16.buffer);
        sendMessage({
          type: "audio",
          data: base64,
          sample_rate: SAMPLE_RATE,
        });
      };

      source.connect(node);
      node.connect(ctx.destination);
      setIsRecording(true);
    } catch (err) {
      console.error("Microphone access denied", err);
    }
  }, [connected, sendMessage]);

  const stopRecording = useCallback(() => {
    processor.current?.disconnect();
    audioCtx.current?.close();
    mediaStream.current?.getTracks().forEach((t) => t.stop());
    processor.current = null;
    audioCtx.current = null;
    mediaStream.current = null;
    setIsRecording(false);
  }, []);

  const toggleRecording = useCallback(() => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  return { isRecording, toggleRecording };
}

function float32ToInt16(float32: Float32Array): Int16Array {
  const int16 = new Int16Array(float32.length);
  for (let i = 0; i < float32.length; i++) {
    const s = Math.max(-1, Math.min(1, float32[i]));
    int16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return int16;
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}
