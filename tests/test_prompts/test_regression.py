import json
import sys
from types import SimpleNamespace

import pytest

from atlas.llm.provider import LLMConfigurationError, LLMResult
from atlas.prompts import regression
from atlas.prompts.golden_set import GOLDEN_SET, ExtractionCase, QACase


def expected_output(case):
    if isinstance(case, ExtractionCase):
        expected = case.expected
        return json.dumps(
            {
                "severity": expected.severity,
                "category": expected.category,
                "entities": list(expected.entities),
                "summary": " ".join(expected.summary_phrases),
            }
        )

    return " ".join(
        (
            *case.expected.required_facts,
            *(f"[{item}]" for item in case.expected.citations),
        )
    )


@pytest.mark.asyncio
async def test_golden_regression_reports_accuracy_latency_cost_and_versions(
    monkeypatch,
):
    ticks = iter(index / 10 for index in range(2 * len(GOLDEN_SET)))
    monkeypatch.setattr(regression, "perf_counter", lambda: next(ticks))

    async def evaluate_case(case):
        return LLMResult(
            content=expected_output(case),
            input_tokens=100,
            output_tokens=20,
            model="test-model",
        )

    report = await regression.run_regression(evaluate_case)

    assert report.accuracy == 1
    assert report.mean_latency_ms == pytest.approx(100)
    assert report.total_cost_usd > 0
    assert report.passed
    assert report.prompt_versions == {
        "ticket_extraction": "1.0.0",
        "grounded_qa": "1.0.0",
    }
    assert all(result.accuracy == 1 for result in report.cases)
    assert json.loads(json.dumps(report.to_dict()))["passed"] is True


@pytest.mark.asyncio
async def test_golden_regression_fails_below_accuracy_threshold():
    async def evaluate_case(_case):
        return LLMResult(
            content="unrelated answer",
            input_tokens=0,
            output_tokens=0,
            model="test-model",
        )

    report = await regression.run_regression(evaluate_case)

    assert report.accuracy < regression.MIN_ACCURACY
    assert not report.passed


def test_extraction_scorer_handles_malformed_model_output():
    score = regression.score_case(GOLDEN_SET[0], "not valid json")

    assert score.correct == 0
    assert score.total > 0


@pytest.mark.asyncio
async def test_regression_rejects_an_empty_golden_set():
    async def evaluate_case(_case):
        raise AssertionError("The evaluator should not be called.")

    with pytest.raises(ValueError, match="at least one case"):
        await regression.run_regression(evaluate_case, cases=())


@pytest.mark.asyncio
async def test_live_evaluator_builds_extraction_and_qa_requests():
    extraction_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=expected_output(GOLDEN_SET[0]),
                )
            )
        ],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        model="test-extraction-model",
    )
    qa_case = next(case for case in GOLDEN_SET if isinstance(case, QACase))
    qa_response = SimpleNamespace(
        output_text=expected_output(qa_case),
        usage=SimpleNamespace(input_tokens=12, output_tokens=6),
        model="test-qa-model",
    )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=self.create_extraction,
                )
            )
            self.responses = SimpleNamespace(create=self.create_qa)
            self.requests = []

        async def create_extraction(self, **kwargs):
            self.requests.append(kwargs)
            return extraction_response

        async def create_qa(self, **kwargs):
            self.requests.append(kwargs)
            return qa_response

    client = FakeClient()
    extraction = await regression._evaluate_live_case(client, GOLDEN_SET[0])
    answer = await regression._evaluate_live_case(client, qa_case)

    assert extraction.input_tokens == 10
    assert extraction.output_tokens == 5
    assert extraction.model == "test-extraction-model"
    assert client.requests[0]["messages"][0]["content"]
    assert answer.input_tokens == 12
    assert answer.output_tokens == 6
    assert answer.model == "test-qa-model"
    assert client.requests[1]["instructions"]
    assert "Record ID: kb-passwords" in client.requests[1]["input"]


def test_live_command_reports_missing_api_key(monkeypatch):
    monkeypatch.setattr(regression.llm_settings, "ATLAS_API_KEY", "")

    with pytest.raises(LLMConfigurationError, match="ATLAS_API_KEY"):
        import asyncio

        asyncio.run(regression._run_live_evaluation())


def test_cli_prints_versioned_metrics(monkeypatch, capsys):
    async def fake_evaluation():
        async def evaluator(case):
            return LLMResult(
                content=expected_output(case),
                input_tokens=1,
                output_tokens=1,
                model="test-model",
            )

        return await regression.run_regression(evaluator)

    monkeypatch.setattr(regression, "_run_live_evaluation", fake_evaluation)
    monkeypatch.setattr(sys, "argv", ["atlas-prompts-eval"])

    regression.main()

    output = json.loads(capsys.readouterr().out)
    assert output["prompt_versions"]["grounded_qa"] == "1.0.0"
    assert output["passed"] is True
