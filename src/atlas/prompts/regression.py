import argparse
import asyncio
import json
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Any

from openai import AsyncOpenAI

from atlas.ingest.config import settings as api_settings
from atlas.llm.config import settings as llm_settings
from atlas.llm.provider import LLMConfigurationError, LLMResult
from atlas.llm.telemetry import calculate_cost
from atlas.prompts.golden_set import GOLDEN_SET, ExtractionCase, GoldenCase, QACase
from atlas.prompts.library import (
    GROUNDED_QA_PROMPT,
    TICKET_EXTRACTION_PROMPT,
    render_grounded_qa_prompt,
    render_ticket_extraction_prompt,
)

MIN_ACCURACY = 0.8
MAX_MEAN_LATENCY_MS = 30_000.0
MAX_TOTAL_COST_USD = 0.10

CaseEvaluator = Callable[[GoldenCase], Awaitable[LLMResult]]


@dataclass(frozen=True)
class CaseScore:
    correct: int
    total: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.total


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    task: str
    correct: int
    checks: int
    accuracy: float
    latency_ms: float
    cost_usd: float
    model: str


@dataclass(frozen=True)
class RegressionReport:
    prompt_versions: dict[str, str]
    cases: tuple[CaseResult, ...]
    accuracy: float
    mean_latency_ms: float
    total_cost_usd: float
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt_versions": self.prompt_versions,
            "cases": [asdict(case) for case in self.cases],
            "metrics": {
                "accuracy": self.accuracy,
                "mean_latency_ms": self.mean_latency_ms,
                "total_cost_usd": self.total_cost_usd,
            },
            "thresholds": {
                "minimum_accuracy": MIN_ACCURACY,
                "maximum_mean_latency_ms": MAX_MEAN_LATENCY_MS,
                "maximum_total_cost_usd": MAX_TOTAL_COST_USD,
            },
            "passed": self.passed,
        }


def score_case(case: GoldenCase, content: str) -> CaseScore:
    if isinstance(case, ExtractionCase):
        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            payload = {}

        if not isinstance(payload, dict):
            payload = {}

        expected = case.expected
        correct = int(
            isinstance(payload.get("severity"), str)
            and payload["severity"].casefold() == expected.severity.casefold()
        )
        correct += int(
            isinstance(payload.get("category"), str)
            and payload["category"].casefold() == expected.category.casefold()
        )

        entities = payload.get("entities")
        normalized_entities = (
            {
                entity.strip().casefold()
                for entity in entities
                if isinstance(entity, str)
            }
            if isinstance(entities, list)
            else set()
        )
        correct += sum(
            entity.strip().casefold() in normalized_entities
            for entity in expected.entities
        )

        summary = payload.get("summary")
        normalized_summary = summary.casefold() if isinstance(summary, str) else ""
        correct += sum(
            phrase.casefold() in normalized_summary
            for phrase in expected.summary_phrases
        )
        total = 2 + len(expected.entities) + len(expected.summary_phrases)
        return CaseScore(correct=correct, total=total)

    normalized_content = content.casefold()
    correct = sum(
        fact.casefold() in normalized_content for fact in case.expected.required_facts
    )
    correct += sum(
        f"[{citation}]".casefold() in normalized_content
        for citation in case.expected.citations
    )
    total = len(case.expected.required_facts) + len(case.expected.citations)
    return CaseScore(correct=correct, total=total)


async def run_regression(
    evaluate_case: CaseEvaluator,
    cases: Sequence[GoldenCase] = GOLDEN_SET,
) -> RegressionReport:
    if not cases:
        raise ValueError("The golden set must contain at least one case.")

    results: list[CaseResult] = []
    total_correct = 0
    total_checks = 0
    total_cost = 0.0
    total_latency = 0.0

    for case in cases:
        started_at = perf_counter()
        model_result = await evaluate_case(case)
        latency_ms = (perf_counter() - started_at) * 1000
        score = score_case(case, model_result.content)
        cost = calculate_cost(model_result)

        total_correct += score.correct
        total_checks += score.total
        total_cost += cost
        total_latency += latency_ms
        results.append(
            CaseResult(
                case_id=case.case_id,
                task="extraction" if isinstance(case, ExtractionCase) else "qa",
                correct=score.correct,
                checks=score.total,
                accuracy=score.accuracy,
                latency_ms=latency_ms,
                cost_usd=cost,
                model=model_result.model,
            )
        )

    accuracy = total_correct / total_checks
    mean_latency = total_latency / len(results)
    passed = (
        accuracy >= MIN_ACCURACY
        and mean_latency <= MAX_MEAN_LATENCY_MS
        and total_cost <= MAX_TOTAL_COST_USD
    )
    return RegressionReport(
        prompt_versions={
            TICKET_EXTRACTION_PROMPT.name: TICKET_EXTRACTION_PROMPT.version,
            GROUNDED_QA_PROMPT.name: GROUNDED_QA_PROMPT.version,
        },
        cases=tuple(results),
        accuracy=accuracy,
        mean_latency_ms=mean_latency,
        total_cost_usd=total_cost,
        passed=passed,
    )


async def _evaluate_live_case(
    client: AsyncOpenAI,
    case: GoldenCase,
) -> LLMResult:
    if isinstance(case, ExtractionCase):
        prompt = render_ticket_extraction_prompt(case.ticket_text)
        extraction_response = await client.chat.completions.create(
            model=llm_settings.llm_model,
            messages=[
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=llm_settings.llm_max_output_tokens,
        )
        content = extraction_response.choices[0].message.content
        extraction_usage = extraction_response.usage
        if not content:
            raise RuntimeError(f"The model returned empty output for {case.case_id}.")
        if extraction_usage is None:
            raise RuntimeError(f"The model returned no usage data for {case.case_id}.")

        return LLMResult(
            content=content,
            input_tokens=extraction_usage.prompt_tokens,
            output_tokens=extraction_usage.completion_tokens,
            model=extraction_response.model,
        )

    if isinstance(case, QACase):
        prompt = render_grounded_qa_prompt(case.question, case.records)
        qa_response = await client.responses.create(
            model=api_settings.openai_model,
            instructions=prompt.system,
            input=prompt.user,
        )
        content = qa_response.output_text
        qa_usage = qa_response.usage
        if not content:
            raise RuntimeError(f"The model returned empty output for {case.case_id}.")
        if qa_usage is None:
            raise RuntimeError(f"The model returned no usage data for {case.case_id}.")

        return LLMResult(
            content=content,
            input_tokens=qa_usage.input_tokens,
            output_tokens=qa_usage.output_tokens,
            model=qa_response.model,
        )

    raise TypeError(f"Unsupported golden case: {type(case).__name__}")


async def _run_live_evaluation() -> RegressionReport:
    if not llm_settings.ATLAS_API_KEY:
        raise LLMConfigurationError("Set ATLAS_API_KEY to run prompt evaluation.")

    async with AsyncOpenAI(
        api_key=llm_settings.ATLAS_API_KEY,
        timeout=llm_settings.llm_timeout,
        max_retries=0,
    ) as client:
        return await run_regression(
            lambda case: _evaluate_live_case(client, case),
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the versioned prompt library against its golden set."
    )
    parser.parse_args()

    try:
        report = asyncio.run(_run_live_evaluation())
    except LLMConfigurationError as exc:
        parser.error(str(exc))

    print(json.dumps(report.to_dict(), indent=2))
    if not report.passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
