from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from codex_termux.config import OpenRouterSettings


class OpenRouterClient:
    def __init__(self, settings: OpenRouterSettings, app_name: str = "codex-termux") -> None:
        self.settings = settings
        self.app_name = app_name

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 800,
        temperature: float = 0.2,
        retries: int = 3,
    ) -> str:
        if not self.settings.api_key:
            raise RuntimeError("Missing OpenRouter API key. Set OPENROUTER_API_KEY or config.")

        payload = {
            "model": self.settings.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        data = json.dumps(payload).encode("utf-8")

        headers = {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://localhost/codex-termux",
            "X-Title": self.app_name,
        }

        delay = 1.0
        last_error: Exception | None = None

        for _ in range(retries):
            req = urllib.request.Request(
                self.settings.api_url,
                data=data,
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=45) as response:
                    raw = response.read().decode("utf-8")
                parsed: dict[str, Any] = json.loads(raw)
                message = parsed.get("choices", [{}])[0].get("message", {})
                content = self._extract_content(message)
                return content.strip()
            except urllib.error.HTTPError as err:
                body = err.read().decode("utf-8", errors="ignore")
                if err.code in (429, 500, 502, 503, 504):
                    last_error = RuntimeError(f"OpenRouter transient error {err.code}: {body}")
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise RuntimeError(f"OpenRouter error {err.code}: {body}") from err
            except (urllib.error.URLError, TimeoutError) as err:
                last_error = RuntimeError(f"OpenRouter network error: {err}")
                time.sleep(delay)
                delay *= 2

        raise RuntimeError(str(last_error) if last_error else "OpenRouter request failed.")

    @staticmethod
    def _extract_content(message: dict[str, Any]) -> str:
        content = message.get("content", "")
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if isinstance(text, str):
                        parts.append(text)
            content = "\n".join(parts)
        if isinstance(content, str) and content.strip():
            return content

        reasoning = message.get("reasoning", "")
        if isinstance(reasoning, str) and reasoning.strip():
            return reasoning

        details = message.get("reasoning_details", [])
        if isinstance(details, list):
            parts = []
            for item in details:
                if isinstance(item, dict):
                    text = item.get("text")
                    if isinstance(text, str) and text.strip():
                        parts.append(text.strip())
            if parts:
                return "\n".join(parts)
        return ""
