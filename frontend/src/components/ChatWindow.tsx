import React, { useEffect, useRef } from "react";
import type { ChatMessage } from "../App";

interface Props {
  messages: ChatMessage[];
}

const ChatWindow: React.FC<Props> = ({ messages }) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="chat-window">
      {messages.length === 0 && (
        <div className="empty-chat">
          <p>👋 Hello! I'm Jarvis, your AI assistant.</p>
          <p>Ask me to build something, or just chat!</p>
        </div>
      )}
      {messages.map((msg, i) => (
        <div key={i} className={`chat-bubble ${msg.role}`}>
          <div className="bubble-role">
            {msg.role === "user" ? "You" : msg.role === "assistant" ? "Jarvis" : "System"}
          </div>
          <div className="bubble-content">{msg.content}</div>
          <div className="bubble-time">
            {msg.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
          </div>
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
};

export default ChatWindow;
