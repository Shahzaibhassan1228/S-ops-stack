"""Base class for all LLM-powered agents."""

from __future__ import annotations

import logging
from typing import Any

from openai import AsyncOpenAI

from backend.config import settings

logger = logging.getLogger("jarvis.agent")


class BaseAgent:
    """Common LLM interaction logic shared by every agent."""

    name: str = "base"
    system_prompt: str = "You are a helpful assistant."

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.llm.api_key,
            base_url=settings.llm.base_url,
        )
        self._model = settings.llm.model

    async def run(self, user_message: str, context: str = "") -> str:
        """Send a prompt to the LLM and return the response text."""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.system_prompt},
        ]
        if context:
            messages.append({"role": "system", "content": f"Context:\n{context}"})
        messages.append({"role": "user", "content": user_message})

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=0.3,
                max_tokens=4096,
            )
            content = response.choices[0].message.content or ""
            logger.info("[%s] response length=%d", self.name, len(content))
            return content
        except Exception:
            logger.exception("[%s] LLM call failed", self.name)
            return f"Error: {self.name} agent failed to get a response."
