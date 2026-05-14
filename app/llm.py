from __future__ import annotations

import json
import requests

from app.config import get_settings


class OllamaClient:
    """Small Ollama client with model fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, prompt: str) -> tuple[str, str]:
        models = [self.settings.ollama_model, *self.settings.ollama_fallback_models]
        last_error: Exception | None = None
        for model in models:
            try:
                response = requests.post(
                    f"{self.settings.ollama_base_url}/api/generate",
                    json=self._payload(model, prompt, stream=False),
                    timeout=self.settings.request_timeout_seconds,
                )
                response.raise_for_status()
                payload = response.json()
                return payload.get("response", "").strip(), model
            except requests.RequestException as exc:
                last_error = exc
        raise RuntimeError(f"Ollama generation failed for all configured models: {last_error}")

    def stream(self, prompt: str):
        response = requests.post(
            f"{self.settings.ollama_base_url}/api/generate",
            json=self._payload(self.settings.ollama_model, prompt, stream=True),
            timeout=self.settings.request_timeout_seconds,
            stream=True,
        )
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            payload = json.loads(line.decode("utf-8"))
            if token := payload.get("response"):
                yield token

    def _payload(self, model: str, prompt: str, stream: bool) -> dict:
        return {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": 0.2,
                "top_p": 0.9,
                "num_predict": 360,
                "repeat_penalty": 1.08,
            },
            "keep_alive": "5m",
        }
