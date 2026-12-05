import json
import uuid
from dataclasses import dataclass

from pydantic import ValidationError

from atlas.llm.config import settings
from atlas.llm.openai_provider import OpenAIProvider
from atlas.llm.provider import LLMProvider
from atlas.llm.schemas import TicketSummary
from atlas.llm.telemetry import calculate_cost, save_telemetry


class CostLimitExceeded(Exception):
    """Raised when a request exceeds the configured cost limit."""


class SummarizationError(Exception):
    """Raised when a model response cannot be converted to a summary."""


@dataclass
class SummarizationResult:
    """Validated ticket summary and estimated request cost."""

    summary: TicketSummary
    estimated_cost_usd: float


class SummarizationService:
    """Generate, validate, and account for LLM ticket summaries."""

    def __init__(self, provider: LLMProvider) -> None:
        """Create the service with an LLM provider implementation."""
        self.provider = provider

    async def summarize(self, ticket_text: str) -> SummarizationResult:
        """Summarize ticket text, retry invalid output, and log usage."""

        request_id = str(uuid.uuid4())

        prompt = f"""
        Analyze the following support ticket.

        Return a JSON object containing:
        - severity: low, medium, high, or critical
        - category: authentication, technical, billing, account, or other
        - entities: list of important names
        - summary: a clear summary of the issue

        Support ticket:
        {ticket_text}
        """

        total_cost = 0.0
        total_input_tokens = 0
        total_output_tokens = 0
        last_result = None

        for attempt in range(settings.llm_max_retries + 1):
            try:
                result = await self.provider.generate(prompt)

                last_result = result

                cost = calculate_cost(result)

                total_cost += cost
                total_input_tokens += result.input_tokens
                total_output_tokens += result.output_tokens

                # Check the cost cap after receiving actual usage.
                if total_cost > settings.llm_cost_cap_usd:
                    save_telemetry(
                        request_id,
                        result,
                        total_cost,
                        "cost_limit_exceeded",
                    )

                    raise CostLimitExceeded(
                        "LLM request exceeded the configured cost limit"
                    )

                parsed = TicketSummary.model_validate_json(result.content)

                save_telemetry(
                    request_id,
                    result,
                    total_cost,
                    "success",
                )

                return SummarizationResult(
                    summary=parsed,
                    estimated_cost_usd=total_cost,
                )

            except CostLimitExceeded:
                raise

            except ValidationError as exc:
                if attempt == settings.llm_max_retries:
                    if last_result is not None:
                        save_telemetry(
                            request_id,
                            last_result,
                            total_cost,
                            "invalid_output",
                        )

                    raise SummarizationError(
                        "Model returned invalid structured output"
                    ) from exc

                prompt += (
                    "\nYour previous response did not match the "
                    "required schema. Correct the JSON and return "
                    "all required fields."
                )

            except json.JSONDecodeError as exc:
                raise SummarizationError("Model returned invalid JSON") from exc

        raise SummarizationError("Unable to summarize ticket")


summarization_service = SummarizationService(provider=OpenAIProvider())
