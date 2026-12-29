import pytest

from atlas.llm.provider import LLMResult
from atlas.llm.schemas import TicketSummary
from atlas.llm.service import SummarizationService
from atlas.prompts.library import RenderedPrompt


class FakeProvider:
    def __init__(self):
        self.calls = 0
        self.prompts: list[RenderedPrompt] = []

    async def generate(self, prompt: RenderedPrompt) -> LLMResult:

        self.calls += 1
        self.prompts.append(prompt)

        if self.calls == 1:
            return LLMResult(
                content='{"severity": "urgent"}',
                input_tokens=100,
                output_tokens=20,
                model="fake-model",
            )

        return LLMResult(
            content=(
                '{"severity":"high",'
                '"category":"authentication",'
                '"entities":["Login Portal"],'
                '"summary":"User cannot access the login portal."}'
            ),
            input_tokens=100,
            output_tokens=30,
            model="fake-model",
        )


@pytest.mark.asyncio
async def test_invalid_output_is_retried(monkeypatch):

    from atlas.llm import service

    monkeypatch.setattr(
        service.settings,
        "llm_max_retries",
        1,
    )

    provider = FakeProvider()

    summarizer = SummarizationService(provider)

    result = await summarizer.summarize("User cannot login to the application.")

    assert isinstance(result.summary, TicketSummary)
    assert result.summary.severity == "high"
    assert provider.calls == 2
    assert provider.prompts[0].name == "ticket_extraction"
    assert provider.prompts[0].version == "1.0.0"
    assert "User cannot login" in provider.prompts[0].user
    assert "previous response did not match" in provider.prompts[1].user
