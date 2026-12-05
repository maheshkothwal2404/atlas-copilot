import time
from datetime import UTC, datetime

import httpx

from atlas.ingest.config import settings
from atlas.ingest.schemas import CorpusRecord
from atlas.models.ticket import Ticket, TicketStatus


def load_rest() -> list[CorpusRecord]:
    """Fetch paginated REST API tickets and normalize them as corpus records."""
    records: list[CorpusRecord] = []

    headers = {"Authorization": f"Bearer {settings.api_key.get_secret_value()}"}

    page = 1

    with httpx.Client(
        timeout=settings.api_timeout,
        headers=headers,
    ) as client:
        while page is not None:
            response = None

            for attempt in range(settings.api_max_retries):
                try:
                    response = client.get(
                        settings.api_url,
                        params={"page": page},
                    )

                    if response.status_code == 429 or response.status_code >= 500:
                        raise httpx.HTTPStatusError(
                            "Temporary API error",
                            request=response.request,
                            response=response,
                        )

                    response.raise_for_status()
                    break

                except (
                    httpx.TimeoutException,
                    httpx.TransportError,
                    httpx.HTTPStatusError,
                ) as exc:
                    if attempt == settings.api_max_retries - 1:
                        raise RuntimeError(f"REST API failed on page {page}") from exc

                    delay = 2**attempt
                    time.sleep(delay)

            if response is None:
                break

            data = response.json()

            for item in data.get("items", []):
                try:
                    ticket = Ticket(
                        ticket_id=item["ticket_id"],
                        title=item["title"],
                        description=item["description"],
                        status=TicketStatus(item["status"]),
                    )

                    created_at = datetime.fromisoformat(item["created_at"])

                    if created_at.tzinfo is None:
                        created_at = created_at.replace(tzinfo=UTC)

                    record = CorpusRecord(
                        record_id=ticket.ticket_id,
                        record_type="ticket",
                        title=ticket.title,
                        content=ticket.description,
                        source="rest",
                        created_at=created_at,
                    )

                    records.append(record)

                except (KeyError, ValueError, TypeError) as exc:
                    print(f"Skipping invalid API record: {exc}")

            page = data.get("next_page")

    return records
