from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import SecretStr

from atlas.api import assistant
from atlas.api.main import app
from atlas.api.store import document_store
from atlas.ingest.config import settings
from atlas.ingest.schemas import CorpusRecord
from atlas.llm.config import settings as llm_settings

client = TestClient(app)


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "service": "Atlas Copilot",
    }


def test_documents_endpoint():

    response = client.get("/documents")

    assert response.status_code == 200

    assert "total_records" in response.json()
    assert "records" in response.json()


def test_documents_limit_validation():

    response = client.get("/documents?limit=0")

    assert response.status_code == 422


def test_ask_endpoint_uses_gpt_4o_mini_and_returns_valid_citations(monkeypatch):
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

    monkeypatch.setattr(document_store, "get_all", lambda: records)
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_model", "gpt-4o-mini")
    monkeypatch.setattr(assistant, "AsyncOpenAI", lambda **kwargs: FakeClient())

    response = client.post("/ask", json={"question": "How do I reset my password?"})

    assert response.status_code == 200
    assert response.json()["citations"] == ["doc-1"]
    assert calls["model"] == "gpt-4o-mini"
    assert "Use the reset link on the sign-in page." in calls["input"]


def test_ask_endpoint_requires_ingested_records(monkeypatch):
    monkeypatch.setattr(document_store, "get_all", list)

    response = client.post("/ask", json={"question": "How do I reset my password?"})

    assert response.status_code == 409


def test_ask_endpoint_rejects_blank_question():
    response = client.post("/ask", json={"question": "   "})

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
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Set ATLAS_API_KEY to enable summarization."
