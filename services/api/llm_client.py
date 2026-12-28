"""Async HTTP client for local Ollama chat completions."""

import httpx

from services.api.config import ApiSettings


class OllamaError(RuntimeError):
    """Raised when Ollama is unreachable or returns an invalid response."""


class OllamaClient:
    """Thin async wrapper around Ollama's /api/chat endpoint."""

    def __init__(self, settings: ApiSettings | None = None) -> None:
        """Initialize the Ollama client from ApiSettings."""
        self.settings = settings or ApiSettings()

    async def chat(self, messages: list[dict[str, str]]) -> str:
        """Send chat messages to Ollama and return the assistant's text reply."""
        payload = {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.settings.ollama_base_url,
                timeout=self.settings.ollama_timeout_seconds,
            ) as client:
                response = await client.post("/api/chat", json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise OllamaError(
                f"Failed to reach Ollama at {self.settings.ollama_base_url}: {exc}"
            ) from exc

        data = response.json()
        content = data.get("message", {}).get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise OllamaError("Ollama returned an empty response.")
        return content.strip()
