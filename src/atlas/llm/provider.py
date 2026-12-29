from dataclasses import dataclass
from typing import Protocol

from atlas.prompts.library import RenderedPrompt


class LLMConfigurationError(RuntimeError):
    """Raised when the LLM provider has no configured API key."""


@dataclass
class LLMResult:
    """Model response content, token usage, and model identifier."""

    content: str

    input_tokens: int

    output_tokens: int

    model: str


class LLMProvider(Protocol):
    """Interface implemented by asynchronous LLM providers."""

    async def generate(self, prompt: RenderedPrompt) -> LLMResult: ...
