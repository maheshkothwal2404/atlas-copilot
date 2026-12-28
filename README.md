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
uv run uvicorn atlas.api.main:app --reload --port 8001
```
Ingest records with `POST /ingest`, then ask a question with `POST /ask` or
stream an answer with `POST /ask/stream`:
```json
{"question": "How do I reset my password?"}
```

## Web client
From a second terminal:
```powershell
cd web
if (!(Test-Path .env.development)) { Copy-Item .env.example .env.development }
npm install
npm run dev
```
The Vite proxy forwards `/api` requests to the backend configured by
`VITE_API_PROXY_TARGET`; the browser API base can be overridden with
`VITE_API_BASE_URL`. The API's allowed browser origins are configured with
`ATLAS_CORS_ORIGINS`.

With the backend running, regenerate the client types after changing API
contracts:
```powershell
cd web
npm run api:types
```
The generator is run in an isolated temporary npm environment because the
generator currently declares a TypeScript 5 peer range while the app uses
TypeScript 6.

The streaming endpoint emits `token` events, then a `complete` event containing
validated citations. A mid-stream upstream failure emits an `error` event;
client cancellation closes the stream and stops generation.
The web client retains partial text with an incomplete/stopped label and retries
as a new answer. It measures time to first token in the status line. Document
lists and completed answers are cached for 30 seconds; re-ingestion invalidates
both caches. Read requests retry once for server/network errors, while chat
generation is retried explicitly by the user.

## Test and lint
```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
```
In `web/`, run `npm run build`, `npm run lint`, and `npm test`.

## Architecture
_Placeholder._ `src/atlas/` holds one package; modules arrive as the project grows:
`models/` (Day 2), `ingest/` (Day 3), `api/` (Day 4), `agents/` (later).