from typing import Literal

from pydantic import BaseModel, Field, field_validator

from atlas.ingest.schemas import CorpusRecord
from atlas.llm.schemas import TicketSummary

SourceFilter = Literal["markdown", "csv", "rest"]
RecordTypeFilter = Literal["document", "ticket"]


class SourceAttribution(BaseModel):
    """Citable record and excerpt used to answer a question."""

    record_id: str
    title: str
    source: str
    excerpt: str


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
    source: SourceFilter | None = None
    record_type: RecordTypeFilter | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        """Reject blank questions and trim surrounding whitespace."""
        if not value.strip():
            raise ValueError("Question cannot be empty")

        return value.strip()


class AskResponse(BaseModel):
    """Grounded answer with source IDs and attribution details."""

    answer: str
    citations: list[str]
    sources: list[SourceAttribution]


class ErrorResponse(BaseModel):
    """Error response returned by the API."""

    detail: str


class SummarizeRequest(BaseModel):
    """Ticket fields submitted for LLM summarization."""

    ticket_id: str = Field(min_length=1)

    title: str = Field(min_length=1)

    description: str = Field(min_length=10, max_length=5000)


class SummarizeResponse(BaseModel):
    """Structured summary and estimated LLM cost for a ticket."""

    ticket_id: str

    result: TicketSummary

    estimated_cost_usd: float
