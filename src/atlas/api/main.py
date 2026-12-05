import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from openai import OpenAIError

from atlas.api.assistant import (
    OpenAIConfigurationError,
    extract_citations,
    generate_answer,
)
from atlas.api.contracts import (
    AskRequest,
    AskResponse,
    DocumentsResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
)
from atlas.api.store import document_store
from atlas.ingest.pipeline import run_pipeline

app = FastAPI(
    title="Atlas Copilot API",
    description="API service for Atlas Copilot ingestion pipeline",
    version="1.0.0",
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


@app.post("/ingest", response_model=IngestResponse)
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


@app.post("/ask", response_model=AskResponse)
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
        raise HTTPException(
            status_code=502,
            detail="The OpenAI request failed.",
        ) from exc

    return AskResponse(
        answer=answer,
        citations=extract_citations(answer, records),
    )