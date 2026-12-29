import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from atlas.api import assistant
from atlas.api.config import ApiSettings
from atlas.api.config import settings as api_settings
from atlas.api.main import app
from atlas.api.store import document_store
from atlas.ingest.config import settings
from atlas.ingest.schemas import CorpusRecord
from atlas.llm.config import settings as llm_settings

client = TestClient(app)
AUTH_TOKEN = "test-access-token"
AUTH_HEADERS = {"Authorization": f"Bearer {AUTH_TOKEN}"}


@pytest.fixture(autouse=True)
def configure_access_token(monkeypatch):
    monkeypatch.setattr(api_settings, "access_token", SecretStr(AUTH_TOKEN))


def test_cors_origins_are_read_from_environment_settings():
    settings = ApiSettings(
        ATLAS_CORS_ORIGINS="https://app.example.com, http://localhost:5173"
    )

    assert settings.allowed_origins == [
        "https://app.example.com",
        "http://localhost:5173",
    ]


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "service": "Atlas Copilot",
    }


def test_spa_fallback_serves_nested_client_routes(monkeypatch, tmp_path):
    index_file = tmp_path / "index.html"
    index_file.write_text("<html>Atlas Copilot</html>", encoding="utf-8")
    monkeypatch.setattr("atlas.api.main.WEB_DIST_DIRECTORY", tmp_path)

    for path in ("/", "/dashboard", "/chat"):
        response = client.get(path)

        assert response.status_code == 200
        assert response.text == "<html>Atlas Copilot</html>"


def test_protected_api_requires_a_valid_bearer_token():
    missing = client.get("/documents")
    invalid = client.get(
        "/documents",
        headers={"Authorization": "Bearer wrong-token"},
    )

    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert invalid.status_code == 401


def test_protected_api_fails_closed_when_token_is_not_configured(monkeypatch):
    monkeypatch.setattr(api_settings, "access_token", None)

    response = client.get("/documents", headers=AUTH_HEADERS)

    assert response.status_code == 503
    assert response.json()["detail"] == "API bearer authentication is not configured."


def test_documents_endpoint():

    response = client.get("/documents", headers=AUTH_HEADERS)

    assert response.status_code == 200

    assert "total_records" in response.json()
    assert "records" in response.json()


def test_documents_limit_validation():

    response = client.get("/documents?limit=0", headers=AUTH_HEADERS)

    assert response.status_code == 422


def test_ask_endpoint_retrieves_filtered_chunks_and_returns_sources(monkeypatch):
    records = [
        CorpusRecord(
            record_id="doc-1",
            record_type="document",
            title="Password reset",
            content="Use the reset link on the sign-in page.",
            source="markdown",
        )
    ]
    calls = {}
    filters = {}

    def retrieve(question, *, source=None, record_type=None):
        filters.update(source=source, record_type=record_type)
        return records

    class FakeResponses:
        async def create(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(
                output_text=("Use the sign-in page reset link. [doc-1] [unknown]")
            )

    class FakeClient:
        responses = FakeResponses()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

    monkeypatch.setattr(document_store, "search", retrieve)
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_model", "gpt-4o-mini")
    monkeypatch.setattr(assistant, "AsyncOpenAI", lambda **kwargs: FakeClient())

    response = client.post(
        "/ask",
        json={
            "question": "How do I reset my password?",
            "source": "markdown",
            "record_type": "document",
        },
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["citations"] == ["doc-1"]
    assert response.json()["sources"] == [
        {
            "record_id": "doc-1",
            "title": "Password reset",
            "source": "markdown",
            "excerpt": "Use the reset link on the sign-in page.",
        }
    ]
    assert filters == {"source": "markdown", "record_type": "document"}
    assert calls["model"] == "gpt-4o-mini"
    assert "Use the reset link on the sign-in page." in calls["input"]


def test_ask_endpoint_returns_no_answer_when_no_relevant_chunks(monkeypatch):
    monkeypatch.setattr(document_store, "search", lambda *_args, **_kwargs: [])

    response = client.post(
        "/ask",
        json={"question": "How do I reset my password?"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": assistant.NO_ANSWER,
        "citations": [],
        "sources": [],
    }


def test_ask_stream_endpoint_sends_tokens_and_valid_citations(monkeypatch):
    records = [
        CorpusRecord(
            record_id="doc-1",
            record_type="document",
            title="Password reset",
            content="Use the reset link on the sign-in page.",
            source="markdown",
        )
    ]

    class FakeStream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        def __aiter__(self):
            async def events():
                yield SimpleNamespace(
                    type="response.output_text.delta",
                    delta="Use the reset link. ",
                )
                yield SimpleNamespace(
                    type="response.output_text.delta",
                    delta="[doc-1] [unknown]",
                )

            return events()

    class FakeResponses:
        def stream(self, **kwargs):
            return FakeStream()

    class FakeClient:
        responses = FakeResponses()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

    monkeypatch.setattr(document_store, "search", lambda *_args, **_kwargs: records)
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_model", "gpt-4o-mini")
    monkeypatch.setattr(assistant, "AsyncOpenAI", lambda **kwargs: FakeClient())

    response = client.post(
        "/ask/stream",
        json={"question": "How do I reset my password?"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert 'event: token\ndata: {"delta": "Use the reset link. "}' in response.text
    assert (
        'event: complete\ndata: {"citations": ["doc-1"], "sources": '
        '[{"record_id": "doc-1", "title": "Password reset", "source": "markdown", '
        '"excerpt": "Use the reset link on the sign-in page."}]}' in response.text
    )


def test_ask_stream_endpoint_streams_no_answer_without_an_api_key(monkeypatch):
    monkeypatch.setattr(document_store, "search", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        assistant,
        "get_openai_api_key",
        lambda: pytest.fail("No-answer responses must not require an API key."),
    )

    response = client.post(
        "/ask/stream",
        json={"question": "How do I reset my password?"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert 'event: token\ndata: {"delta": "' + assistant.NO_ANSWER in response.text
    assert 'event: complete\ndata: {"citations": [], "sources": []}' in response.text


def test_stream_answer_closes_openai_stream_when_cancelled(monkeypatch):
    closed = {"client": False, "stream": False}

    class FakeStream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            closed["stream"] = True

        def __aiter__(self):
            async def events():
                yield SimpleNamespace(
                    type="response.output_text.delta",
                    delta="First token",
                )
                await asyncio.Event().wait()

            return events()

    class FakeResponses:
        def stream(self, **kwargs):
            return FakeStream()

    class FakeClient:
        responses = FakeResponses()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            closed["client"] = True

    monkeypatch.setattr(assistant, "AsyncOpenAI", lambda **kwargs: FakeClient())
    records = [
        CorpusRecord(
            record_id="doc-1",
            record_type="document",
            title="Support guide",
            content="Example content.",
            source="markdown",
        )
    ]

    async def cancel_stream():
        stream = assistant.stream_answer("Question", records, "test-key")
        first_event = await stream.__anext__()
        await stream.aclose()
        assert first_event.startswith("event: token")

    asyncio.run(cancel_stream())

    assert closed == {"client": True, "stream": True}


def test_stream_answer_emits_an_error_event_for_failed_response(monkeypatch):
    class FakeStream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        def __aiter__(self):
            async def events():
                yield SimpleNamespace(type="response.failed")

            return events()

    class FakeResponses:
        def stream(self, **kwargs):
            return FakeStream()

    class FakeClient:
        responses = FakeResponses()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

    monkeypatch.setattr(assistant, "AsyncOpenAI", lambda **kwargs: FakeClient())
    records = [
        CorpusRecord(
            record_id="doc-1",
            record_type="document",
            title="Support guide",
            content="Example content.",
            source="markdown",
        )
    ]

    async def collect_events():
        return [
            event
            async for event in assistant.stream_answer(
                "Question",
                records,
                "test-key",
            )
        ]

    events = asyncio.run(collect_events())

    assert len(events) == 1
    assert events[0].startswith("event: error")
    assert '"status": 502' in events[0]


def test_ask_endpoint_rejects_blank_question():
    response = client.post(
        "/ask",
        json={"question": "   "},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_summarize_endpoint_requires_llm_api_key(monkeypatch):
    monkeypatch.setattr(llm_settings, "ATLAS_API_KEY", "")

    response = client.post(
        "/summarize",
        json={
            "ticket_id": "ticket-1",
            "title": "Cannot sign in",
            "description": "The password reset link does not work.",
        },
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Set ATLAS_API_KEY to enable summarization."
