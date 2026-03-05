"""
Async wrapper around the Ollama HTTP API.
Supports chat and generate endpoints with streaming and retry logic.
"""

import asyncio
import logging
from typing import AsyncGenerator

import httpx

import config

logger = logging.getLogger("ollama_client")


class OllamaClient:
    """
    Async Ollama client.

    Usage:
        client = OllamaClient()
        response = await client.chat([{"role": "user", "content": "Hello!"}])
        print(response)
    """

    def __init__(
        self,
        base_url: str = config.OLLAMA_BASE_URL,
        model: str = config.OLLAMA_MODEL,
        timeout: int = config.OLLAMA_TIMEOUT,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)

    # ------------------------------------------------------------------
    # Chat completion
    # ------------------------------------------------------------------

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        stream: bool = False,
    ) -> str:
        """
        Send a chat message to Ollama.

        Args:
            messages: List of {"role": ..., "content": ...} dicts.
            model: Override the default model.
            stream: If True, returns streamed text (not supported in this sync wrapper).

        Returns:
            The assistant's reply as a string.
        """
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": False,
        }

        for attempt in range(3):
            try:
                resp = await self._client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                return data["message"]["content"]
            except httpx.ConnectError:
                logger.error(
                    "Cannot connect to Ollama at %s. Is 'ollama serve' running?",
                    self.base_url,
                )
                raise
            except httpx.HTTPStatusError as e:
                logger.error("Ollama HTTP error: %s", e)
                raise
            except Exception as e:
                logger.warning("Ollama attempt %d failed: %s", attempt + 1, e)
                if attempt < 2:
                    await asyncio.sleep(1.0)
                else:
                    raise

        return ""

    # ------------------------------------------------------------------
    # Streaming chat
    # ------------------------------------------------------------------

    async def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """Yield text chunks from a streaming chat response."""
        import json

        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": True,
        }
        async with self._client.stream(
            "POST", f"{self.base_url}/api/chat", json=payload
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.strip():
                    try:
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        pass

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    async def list_models(self) -> list[str]:
        """Return a list of locally available Ollama model names."""
        try:
            resp = await self._client.get(f"{self.base_url}/api/tags")
            resp.raise_for_status()
            return [m["name"] for m in resp.json().get("models", [])]
        except Exception as e:
            logger.error("Failed to list Ollama models: %s", e)
            return []

    async def is_available(self) -> bool:
        """Ping Ollama to check if it is reachable."""
        try:
            resp = await self._client.get(f"{self.base_url}/api/tags", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    async def close(self) -> None:
        await self._client.aclose()


# --- Global singleton ---
_ollama: OllamaClient | None = None


def get_ollama_client() -> OllamaClient:
    global _ollama
    if _ollama is None:
        _ollama = OllamaClient()
    return _ollama
