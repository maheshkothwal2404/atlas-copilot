import httpx
from pydantic import SecretStr

from atlas.ingest import rest_loader
from atlas.ingest.config import Settings


def test_rest_loader_success(monkeypatch):

    def mock_handler(request):

        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "ticket_id": "API001",
                        "title": "Login Issue",
                        "description": "Unable to login",
                        "status": "open",
                        "created_at": "2026-12-01T10:00:00",
                    }
                ],
                "next_page": None,
            },
        )

    transport = httpx.MockTransport(mock_handler)
    client_class = httpx.Client

    monkeypatch.setattr(
        rest_loader.settings,
        "api_url",
        "https://example.com/api/tickets",
    )

    monkeypatch.setattr(
        rest_loader.settings,
        "api_key",
        SecretStr("test-key"),
    )

    monkeypatch.setattr(
        rest_loader.settings,
        "api_max_retries",
        1,
    )

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: client_class(
            transport=transport,
            **kwargs,
        ),
    )

    records = rest_loader.load_rest()

    assert len(records) == 1
    assert records[0].record_id == "API001"
    assert records[0].source == "rest"


def test_settings_keep_openai_and_rest_keys_separate(monkeypatch):
    """Verify OpenAI and REST credentials use separate environment variables."""
    monkeypatch.setenv("ATLAS_API_KEY", "openai-test-key")
    monkeypatch.setenv("ATLAS_REST_API_KEY", "rest-test-key")

    settings = Settings(_env_file=None)

    assert settings.openai_api_key.get_secret_value() == "openai-test-key"
    assert settings.api_key.get_secret_value() == "rest-test-key"
    assert "openai-test-key" not in repr(settings)
    assert "rest-test-key" not in repr(settings)
