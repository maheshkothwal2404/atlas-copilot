# Atlas Copilot

An enterprise support-and-knowledge copilot: ingests tickets and documents,
answers questions with citations, and will act through a team of agents.

## Setup
```bash
git clone https://github.com/<you>/atlas-copilot && cd atlas-copilot
uv sync            # creates .venv from uv.lock, dev tools included
```

## Run
```bash
uv run atlas --version
```

## Ask questions
Set `ATLAS_API_KEY` to your OpenAI API key in the environment or in `.env`. The
API uses GPT-4o Mini (`gpt-4o-mini`) by default; set `ATLAS_LLM_MODEL` to
override it. If using REST ticket ingestion, configure its separate credential
as `ATLAS_REST_API_KEY`.
Start the API with:
```bash
uv run uvicorn atlas.api.main:app --reload
```
Ingest records with `POST /ingest`, then ask a question with `POST /ask`:
```json
{"question": "How do I reset my password?"}
```

## Test and lint
```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

## Architecture
_Placeholder._ `src/atlas/` holds one package; modules arrive as the project grows:
`models/` (Day 2), `ingest/` (Day 3), `api/` (Day 4), `agents/` (later).