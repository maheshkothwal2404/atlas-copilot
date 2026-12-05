from openai import AsyncOpenAI

from atlas.llm.config import settings
from atlas.llm.provider import LLMConfigurationError, LLMResult


class OpenAIProvider:
    """Generate structured ticket summaries with OpenAI's async client."""

    def __init__(self) -> None:
        """Create a provider with a lazily initialized client."""
        self.client: AsyncOpenAI | None = None

    async def generate(self, prompt: str) -> LLMResult:
        """Generate a response and return content with token usage."""

        if not settings.ATLAS_API_KEY:
            raise LLMConfigurationError("Set ATLAS_API_KEY to enable summarization.")

        if self.client is None:
            self.client = AsyncOpenAI(
                api_key=settings.ATLAS_API_KEY,
                timeout=settings.llm_timeout,
                max_retries=0,
            )

        response = await self.client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an enterprise support ticket analyst. "
                        "Return only valid JSON with severity, category, "
                        "entities, and summary. Follow the requested "
                        "allowed values exactly."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=settings.llm_max_output_tokens,
        )

        message = response.choices[0].message.content

        if message is None:
            raise ValueError("The model returned empty content")

        usage = response.usage

        return LLMResult(
            content=message,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            model=response.model,
        )
