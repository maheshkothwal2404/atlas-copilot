import asyncio
import secrets
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from openai import OpenAIError

from atlas.api.assistant import (
    NO_ANSWER,
    OpenAIConfigurationError,
    extract_citations,
    generate_answer,
    get_openai_api_key,
    source_attributions,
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
    SourceAttribution,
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
WEB_DIST_DIRECTORY = Path(__file__).resolve().parents[3] / "web" / "dist"

# Maximum number of simultaneous ingestion requests.
ingestion_semaphore = asyncio.Semaphore(2)
bearer_scheme = HTTPBearer(auto_error=False)


async def require_access_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> None:
    configured_token = api_settings.access_token
    if configured_token is None or not configured_token.get_secret_value():
        raise HTTPException(
            status_code=503,
            detail="API bearer authentication is not configured.",
        )

    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode("utf-8"),
        configured_token.get_secret_value().encode("utf-8"),
    ):
        raise HTTPException(
            status_code=401,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:

    return HealthResponse(
        status="healthy",
        service="Atlas Copilot",
    )


@app.post(
    "/ingest",
    response_model=IngestResponse,
    dependencies=[Depends(require_access_token)],
    responses={
        401: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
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

            await asyncio.to_thread(document_store.save, records)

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


@app.get(
    "/documents",
    response_model=DocumentsResponse,
    dependencies=[Depends(require_access_token)],
    responses={
        401: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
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
    dependencies=[Depends(require_access_token)],
    responses={
        401: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def ask(request: AskRequest) -> AskResponse:
    """Retrieve relevant source chunks and answer with validated citations."""
    records = await asyncio.to_thread(
        document_store.search,
        request.question,
        source=request.source,
        record_type=request.record_type,
    )
    if not records:
        return AskResponse(answer=NO_ANSWER, citations=[], sources=[])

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

    citations = extract_citations(answer, records)
    return AskResponse(
        answer=answer,
        citations=citations,
        sources=[
            SourceAttribution(**source)
            for source in source_attributions(answer, records)
        ],
    )


@app.post(
    "/ask/stream",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Server-sent answer tokens followed by citations or an error.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        },
        401: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    dependencies=[Depends(require_access_token)],
)
async def ask_stream(request: AskRequest) -> StreamingResponse:
    """Stream a retrieved, grounded answer as server-sent events."""
    records = await asyncio.to_thread(
        document_store.search,
        request.question,
        source=request.source,
        record_type=request.record_type,
    )

    if records:
        try:
            api_key = get_openai_api_key()
        except OpenAIConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    else:
        api_key = ""

    return StreamingResponse(
        stream_answer(request.question, records, api_key),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post(
    "/summarize",
    response_model=SummarizeResponse,
    dependencies=[Depends(require_access_token)],
    responses={
        401: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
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


if (WEB_DIST_DIRECTORY / "assets").is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=WEB_DIST_DIRECTORY / "assets"),
        name="web-assets",
    )


@app.get("/{file_path:path}", include_in_schema=False)
async def serve_web_app(file_path: str) -> FileResponse:
    dist_directory = WEB_DIST_DIRECTORY.resolve()
    if not dist_directory.is_dir():
        raise HTTPException(status_code=404, detail="Web application is not built.")

    requested_file = (dist_directory / file_path).resolve()
    if not requested_file.is_relative_to(dist_directory):
        raise HTTPException(status_code=404, detail="File not found.")
    if requested_file.is_file():
        return FileResponse(requested_file)
    if Path(file_path).suffix:
        raise HTTPException(status_code=404, detail="File not found.")

    return FileResponse(dist_directory / "index.html")
