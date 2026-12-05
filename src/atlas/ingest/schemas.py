from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CorpusRecord(BaseModel):
    """Common normalized record used by Atlas Copilot."""

    model_config = ConfigDict(str_strip_whitespace=True)

    record_id: str = Field(min_length=1)
    record_type: Literal["document", "ticket"]

    title: str = Field(min_length=1)
    content: str = Field(min_length=1)

    source: Literal["markdown", "csv", "rest"]

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("record_id", "title", "content")
    @classmethod
    def validate_required_fields(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field cannot be empty")

        return value
