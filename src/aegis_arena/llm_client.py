from __future__ import annotations
import os
from typing import Optional, Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Unified wrapper around the OpenAI Responses API with deterministic --mock fallback."""

    def __init__(self, model: Optional[str] = None, mock: bool = False):
        self.model = model or os.getenv("AEGIS_MODEL", "gpt-4o-mini")
        self.mock = mock
        self._client = None
        if not self.mock:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise RuntimeError("OPENAI_API_KEY is not set. Export OPENAI_API_KEY or run with --mock.")
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)

    def generate_text(self, instructions: str, user_input: str) -> str:
        if self.mock:
            return f"[MOCK RESPONSE] {user_input[:120]}"
        rsp = self._client.responses.create(
            model=self.model,
            instructions=instructions,
            input=user_input,
        )
        return rsp.output_text

    def generate_structured(self, instructions: str, user_input: str, schema: Type[T]) -> T:
        if self.mock:
            raise NotImplementedError("Mock structured calls are handled by agent-specific mock hooks.")
        rsp = self._client.responses.parse(
            model=self.model,
            instructions=instructions,
            input=user_input,
            text_format=schema,
        )
        for item in rsp.output:
            if getattr(item, "type", None) == "message":
                for content in item.content:
                    if getattr(content, "parsed", None) is not None:
                        return content.parsed
        raise ValueError("Failed to parse structured output from OpenAI Responses API.")
