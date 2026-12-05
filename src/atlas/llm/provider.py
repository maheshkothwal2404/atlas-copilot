from dataclasses import dataclass
from typing import Protocol


class LLMConfigurationError(RuntimeError):
    """Raised when the LLM provider has no configured API key."""


@dataclass
class LLMResult:
    content: str

    input_tokens: int

    output_tokens: int

    model: str


class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> LLMResult: ...
