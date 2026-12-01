from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum

from atlas.exceptions import ValidationError


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    created_at: datetime | None = None

    def __post_init__(self) -> None:

        if not self.ticket_id.strip():
            raise ValidationError("Ticket ID cannot be empty")

        if not self.title.strip():
            raise ValidationError("Ticket title cannot be empty")

        if not self.description.strip():
            raise ValidationError("Ticket description cannot be empty")

        if self.created_at is None:
            object.__setattr__(
                self,
                "created_at",
                datetime.now(UTC),
            )
