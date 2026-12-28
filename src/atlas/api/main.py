import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import OpenAIError

from atlas.api.assistant import (
    OpenAIConfigurationError,
    extract_citations,
    generate_answer,
    get_openai_api_key,
    stream_answer,
)
from atlas.api.config import settings as api_settings
from atlas.api.contracts import (
    AskRequest,
    AskResponse,
    DocumentsResponse,
    ErrorResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    SummarizeRequest,
    SummarizeResponse,
)
from atlas.api.store import document_store
from atlas.ingest.pipeline import run_pipeline
from atlas.llm.provider import LLMConfigurationError
from atlas.llm.service import (
    CostLimitExceeded,
    SummarizationError,
    summarization_service,
)

app = FastAPI(
    title="Atlas Copilot API",
    description="API service for Atlas Copilot ingestion pipeline",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=api_settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIRECTORY = Path("data")

# Maximum number of simultaneous ingestion requests.
ingestion_semaphore = asyncio.Semaphore(2)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:

    return HealthResponse(
        status="healthy",
        service="Atlas Copilot",
    )


@app.post(
    "/ingest",
    response_model=IngestResponse,
    responses={500: {"model": ErrorResponse}},
)
async def ingest_data(
    request: IngestRequest,
) -> IngestResponse:

    async with ingestion_semaphore:
        try:
            records = await asyncio.to_thread(
                run_pipeline,
                DATA_DIRECTORY,
                request.include_rest,
            )

            document_store.save(records)

            return IngestResponse(
                message="Ingestion completed successfully",
                total_records=len(records),
                records=records,
            )

        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Ingestion failed: {exc}",
            ) from exc


@app.get("/documents", response_model=DocumentsResponse)
async def get_documents(
    limit: int = Query(default=100, ge=1, le=500),
) -> DocumentsResponse:

    records = document_store.get_all()

    return DocumentsResponse(
        total_records=len(records),
        records=records[:limit],
    )


@app.post(
    "/ask",
    response_model=AskResponse,
    responses={
        409: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def ask(request: AskRequest) -> AskResponse:
    """Answer a question using ingested records and return valid citations."""
    records = document_store.get_all()

    if not records:
        raise HTTPException(
            status_code=409,
            detail="No documents are available. Ingest documents before asking a question.",
        )

    try:
        answer = await generate_answer(request.question, records)
    except OpenAIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OpenAIError as exc:
        print(f"OpenAI API Error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=502,
            detail="The OpenAI request failed.",
        ) from exc

    return AskResponse(
        answer=answer,
        citations=extract_citations(answer, records),
    )


@app.post(
    "/ask/stream",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Server-sent answer tokens followed by citations or an error.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        },
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def ask_stream(request: AskRequest) -> StreamingResponse:
    """Stream a grounded answer as server-sent events."""
    records = document_store.get_all()
    if not records:
        raise HTTPException(
            status_code=409,
            detail="No documents are available. Ingest documents before asking a question.",
        )

    try:
        api_key = get_openai_api_key()
    except OpenAIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return StreamingResponse(
        stream_answer(request.question, records, api_key),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/summarize", response_model=SummarizeResponse)
async def summarize_ticket(
    request: SummarizeRequest,
) -> SummarizeResponse:
    """Summarize a support ticket and return its estimated cost."""

    ticket_text = (
        f"Ticket ID: {request.ticket_id}\n"
        f"Title: {request.title}\n"
        f"Description: {request.description}"
    )

    try:
        result = await summarization_service.summarize(ticket_text)

        return SummarizeResponse(
            ticket_id=request.ticket_id,
            result=result.summary,
            estimated_cost_usd=result.estimated_cost_usd,
        )

    except LLMConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    except CostLimitExceeded as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
        ) from exc

    except SummarizationError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc
