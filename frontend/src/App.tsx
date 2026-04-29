import React, { useState, useCallback } from "react";
import ChatWindow from "./components/ChatWindow";
import VoiceButton from "./components/VoiceButton";
import LogsPanel from "./components/LogsPanel";
import CodePreview from "./components/CodePreview";
import { useWebSocket } from "./hooks/useWebSocket";
import { useVoice } from "./hooks/useVoice";

export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: Date;
}

const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const WS_URL = `${wsProtocol}//${window.location.host}/ws`;

const App: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [logs, setLogs] = useState<string[]>([]);
  const [code, setCode] = useState<string>("");
  const [files, setFiles] = useState<string[]>([]);
  const [status, setStatus] = useState<string>("Disconnected");
  const [inputText, setInputText] = useState("");

  const addMessage = useCallback((role: ChatMessage["role"], content: string) => {
    setMessages((prev) => [...prev, { role, content, timestamp: new Date() }]);
  }, []);

  const handleMessage = useCallback(
    (data: Record<string, unknown>) => {
      const type = data.type as string;

      switch (type) {
        case "response":
          addMessage("assistant", data.text as string);
          if (Array.isArray(data.logs)) setLogs((prev) => [...prev, ...(data.logs as string[])]);
          if (data.code) setCode(data.code as string);
          if (Array.isArray(data.files)) setFiles(data.files as string[]);
          setStatus("Ready");
          break;
        case "transcript":
          addMessage("user", data.text as string);
          break;
        case "status":
          setStatus(data.message as string);
          break;
        case "vad":
          setStatus(data.speech ? "Listening…" : "Processing…");
          break;
        case "exit":
          setStatus("Session ended");
          break;
        case "error":
          addMessage("system", `Error: ${data.message}`);
          break;
        case "pong":
          break;
        default:
          break;
      }
    },
    [addMessage]
  );

  const { connected, sendMessage } = useWebSocket(WS_URL, handleMessage, setStatus);

  const { isRecording, toggleRecording } = useVoice(sendMessage, connected);

  const handleSend = useCallback(() => {
    if (!inputText.trim() || !connected) return;
    addMessage("user", inputText);
    sendMessage({ type: "chat", text: inputText });
    setInputText("");
  }, [inputText, connected, addMessage, sendMessage]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
    },
    [handleSend]
  );

  return (
    <div className="app">
      <header className="app-header">
        <div className="logo">
          <span className="logo-icon">🤖</span>
          <h1>Jarvis AI Assistant</h1>
        </div>
        <div className="status-bar">
          <span className={`status-dot ${connected ? "online" : "offline"}`} />
          <span className="status-text">{status}</span>
        </div>
      </header>

      <main className="app-main">
        <div className="left-panel">
          <ChatWindow messages={messages} />

          <div className="input-area">
            <textarea
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Type a message or use voice…"
              rows={2}
              disabled={!connected}
            />
            <button className="send-btn" onClick={handleSend} disabled={!connected || !inputText.trim()}>
              Send
            </button>
            <VoiceButton
              isRecording={isRecording}
              onToggle={toggleRecording}
              disabled={!connected}
            />
          </div>
        </div>

        <div className="right-panel">
          <CodePreview code={code} files={files} />
          <LogsPanel logs={logs} />
        </div>
      </main>
    </div>
  );
};

export default App;
