import json
import logging
import re
from collections.abc import AsyncIterator
from typing import TypedDict

from openai import AsyncOpenAI, OpenAIError

from atlas.ingest.config import settings
from atlas.ingest.schemas import CorpusRecord
from atlas.prompts.library import render_grounded_qa_prompt

logger = logging.getLogger(__name__)


class TokenEvent(TypedDict):
    delta: str


class CompleteEvent(TypedDict):
    citations: list[str]
    sources: list[dict[str, str]]


class ErrorEvent(TypedDict):
    status: int
    message: str


class OpenAIConfigurationError(RuntimeError):
    """Raised when OpenAI question answering has no configured API key."""


NO_ANSWER = (
    "I couldn't find information in the available sources to answer that question."
)


def get_openai_api_key() -> str:
    """Return the configured API key or raise a configuration error."""
    api_key = settings.openai_api_key.get_secret_value()
    if not api_key:
        raise OpenAIConfigurationError(
            "Set ATLAS_API_KEY to enable question answering."
        )
    return api_key


def _sse(
    event: str,
    payload: TokenEvent | CompleteEvent | ErrorEvent,
) -> str:
    return f"event: {event}\ndata: {json.dumps(payload)}\n\n"


async def generate_answer(question: str, records: list[CorpusRecord]) -> str:
    """Generate an answer grounded in the supplied corpus records."""
    api_key = get_openai_api_key()
    prompt = render_grounded_qa_prompt(question, records)

    async with AsyncOpenAI(api_key=api_key) as client:
        response = await client.responses.create(
            model=settings.openai_model,
            instructions=prompt.system,
            input=prompt.user,
        )

    return response.output_text


async def stream_answer(
    question: str,
    records: list[CorpusRecord],
    api_key: str,
) -> AsyncIterator[str]:
    """Stream answer deltas and a final citation event as SSE frames."""
    if not records:
        yield _sse("token", {"delta": NO_ANSWER})
        yield _sse("complete", {"citations": [], "sources": []})
        return

    answer = ""
    prompt = render_grounded_qa_prompt(question, records)

    try:
        async with (
            AsyncOpenAI(api_key=api_key) as client,
            client.responses.stream(
                model=settings.openai_model,
                instructions=prompt.system,
                input=prompt.user,
            ) as stream,
        ):
            async for event in stream:
                if event.type == "response.output_text.delta":
                    answer += event.delta
                    yield _sse("token", {"delta": event.delta})
                elif event.type == "response.failed":
                    yield _sse(
                        "error",
                        {
                            "status": 502,
                            "message": "The OpenAI request failed.",
                        },
                    )
                    return
    except OpenAIError as exc:
        logger.error(
            "OpenAI streaming request failed: %s",
            type(exc).__name__,
        )
        yield _sse(
            "error",
            {
                "status": 502,
                "message": "The OpenAI request failed.",
            },
        )
        return

    yield _sse(
        "complete",
        {
            "citations": extract_citations(answer, records),
            "sources": source_attributions(answer, records),
        },
    )


def extract_citations(answer: str, records: list[CorpusRecord]) -> list[str]:
    """Keep answer citations that match IDs in the supplied records."""
    valid_ids = {record.record_id for record in records}
    cited_ids = dict.fromkeys(re.findall(r"\[([^\[\]]+)\]", answer))
    return [record_id for record_id in cited_ids if record_id in valid_ids]


def source_attributions(
    answer: str,
    records: list[CorpusRecord],
) -> list[dict[str, str]]:
    """Return unique cited source metadata with a short supporting excerpt."""
    by_id: dict[str, CorpusRecord] = {}
    for record in records:
        by_id.setdefault(record.record_id, record)

    sources: list[dict[str, str]] = []
    for record_id in extract_citations(answer, records):
        record = by_id[record_id]
        sources.append(
            {
                "record_id": record.record_id,
                "title": record.title,
                "source": record.source,
                "excerpt": record.content[:300],
            }
        )
    return sources
