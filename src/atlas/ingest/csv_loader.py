import csv
from datetime import UTC, datetime
from pathlib import Path

from atlas.ingest.schemas import CorpusRecord
from atlas.models.ticket import Ticket, TicketStatus


def load_csv(file_path: Path) -> list[CorpusRecord]:
    """Load valid ticket rows from a CSV file as corpus records."""
    records: list[CorpusRecord] = []

    with file_path.open(mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):
            try:
                ticket = Ticket(
                    ticket_id=row["ticket_id"],
                    title=row["title"],
                    description=row["description"],
                    status=TicketStatus(row["status"]),
                )

                created_at = datetime.fromisoformat(row["created_at"])

                if created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=UTC)

                record = CorpusRecord(
                    record_id=ticket.ticket_id,
                    record_type="ticket",
                    title=ticket.title,
                    content=ticket.description,
                    source="csv",
                    created_at=created_at,
                )

                records.append(record)

            except (KeyError, ValueError, TypeError) as exc:
                print(f"Skipping CSV row {row_number}: {exc}")

    return records
