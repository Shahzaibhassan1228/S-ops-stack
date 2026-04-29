"""In-memory conversation history with sliding window."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Message:
    role: str  # "user" | "assistant" | "system"
    content: str


class ConversationHistory:
    """Maintains a sliding window of conversation messages."""

    def __init__(self, max_messages: int = 50) -> None:
        self._messages: list[Message] = []
        self._max = max_messages

    def add(self, role: str, content: str) -> None:
        self._messages.append(Message(role=role, content=content))
        if len(self._messages) > self._max:
            self._messages = self._messages[-self._max :]

    def get_context(self, last_n: int = 10) -> str:
        """Return the last *n* messages formatted as context."""
        recent = self._messages[-last_n:]
        return "\n".join(f"[{m.role}] {m.content}" for m in recent)

    def clear(self) -> None:
        self._messages.clear()

    @property
    def messages(self) -> list[Message]:
        return list(self._messages)
