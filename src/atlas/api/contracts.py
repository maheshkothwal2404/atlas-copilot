from pydantic import BaseModel, Field, field_validator

from atlas.ingest.schemas import CorpusRecord


class IngestRequest(BaseModel):
    """Request received when ingestion is started."""

    include_rest: bool = False


class IngestResponse(BaseModel):
    """Response returned after ingestion."""

    message: str
    total_records: int
    records: list[CorpusRecord]


class HealthResponse(BaseModel):
    """Health-check response."""

    status: str
    service: str


class DocumentsResponse(BaseModel):
    """Response containing ingested documents."""

    total_records: int
    records: list[CorpusRecord]


class AskRequest(BaseModel):
    """Question submitted to the copilot."""

    question: str = Field(min_length=1)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        """Reject blank questions and trim surrounding whitespace."""
        if not value.strip():
            raise ValueError("Question cannot be empty")

        return value.strip()


class AskResponse(BaseModel):
    """Answer and source record IDs returned by the copilot."""

    answer: str
    citations: list[str]
