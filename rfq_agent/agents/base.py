from __future__ import annotations

import json
import os
from dataclasses import asdict, is_dataclass
from typing import Any

try:
    from anthropic import Anthropic
except ImportError:  # pragma: no cover
    Anthropic = None

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv():
        return False

load_dotenv()


class JSONAgentError(RuntimeError):
    pass


class BaseAgent:
    def __init__(self, system_prompt: str, model: str | None = None, max_retries: int = 2) -> None:
        self.system_prompt = system_prompt
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        self.max_retries = max_retries
        api_key = os.getenv("ANTHROPIC_API_KEY")
        self.client = Anthropic(api_key=api_key) if api_key and Anthropic is not None else None

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.client is None:
            return self.mock_response(payload)
        last_error: Exception | None = None
        for _ in range(self.max_retries + 1):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2000,
                    system=self.system_prompt,
                    messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                )
                text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text")
                return json.loads(text)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        raise JSONAgentError(f"Agent failed after retries: {last_error}")

    def mock_response(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @staticmethod
    def serialize(value: Any) -> Any:
        if is_dataclass(value):
            return asdict(value)
        if isinstance(value, list):
            return [BaseAgent.serialize(item) for item in value]
        if isinstance(value, dict):
            return {key: BaseAgent.serialize(item) for key, item in value.items()}
        return value
