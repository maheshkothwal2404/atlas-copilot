from dataclasses import dataclass
from datetime import UTC, datetime

from atlas.exceptions import ValidationError


@dataclass(frozen=True)
class Document:
    """Immutable source document with content and creation timestamp."""

    document_id: str
    title: str
    content: str
    source: str
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        """Validate required fields and set a default creation time."""

        if not self.document_id.strip():
            raise ValidationError("Document ID cannot be empty")

        if not self.title.strip():
            raise ValidationError("Document title cannot be empty")

        if not self.content.strip():
            raise ValidationError("Document content cannot be empty")

        if not self.source.strip():
            raise ValidationError("Document source cannot be empty")

        if self.created_at is None:
            object.__setattr__(
                self,
                "created_at",
                datetime.now(UTC),
            )
