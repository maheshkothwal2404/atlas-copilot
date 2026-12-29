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
Set `ATLAS_ACCESS_TOKEN` to a long, private bearer token before using protected
API endpoints. `/health` is public; ingestion, document, question, and
summarization endpoints require the token.
Start the API with:
```bash
uv run uvicorn atlas.api.main:app --reload --port 8001
```
Ingest records with `POST /ingest`, then ask a question with `POST /ask` or
stream an answer with `POST /ask/stream`:
```json
{"question": "How do I reset my password?"}
```
Send the token in an `Authorization: Bearer <token>` header. The web client
prompts for the token and keeps it in session storage until sign-out or the
browser session ends.

## Grounded retrieval (Day 11)
Ingestion splits each record into overlapping text chunks, embeds them locally
with Chroma's default ONNX embedding model, and stores the vectors in the
persistent `data/chroma/` index. The model is downloaded the first time Chroma
embeds data. Docker Compose keeps this index in the `atlas_chroma` named volume.
`POST /ask` and `/ask/stream` retrieve up to five relevant chunks before
generating an answer. Requests may include `source` (`markdown`, `csv`, or
`rest`) and/or `record_type` (`document` or `ticket`) to filter using chunk
metadata. If no relevant chunks pass the cosine-distance cutoff, Atlas returns
a clear no-answer response without calling the LLM. Completed answers include
validated citation IDs and source titles/excerpts; citation links in chat jump
to their supporting excerpts.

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
validated citations and source attributions. A mid-stream upstream failure
emits an `error` event; client cancellation closes the stream and stops
generation.
The web client retains partial text with an incomplete/stopped label and retries
as a new answer. It measures time to first token in the status line. Document
lists and completed answers are cached for 30 seconds; re-ingestion invalidates
both caches. Read requests retry once for server/network errors, while chat
generation is retried explicitly by the user.

## Prompt library and evaluation
Ticket extraction and grounded Q&A prompts live in `src/atlas/prompts/` as
separately versioned templates. Increment a template's version when its wording
or behavior changes. The synthetic golden set checks both tasks against
expected fields, facts, and citations; it is deliberately small, so add
independent holdout cases before using its score as evidence of general quality.

Run the offline scoring tests with `uv run pytest`. To evaluate the current
templates against the live model and report accuracy, mean latency, estimated
cost, and prompt versions, run:
```bash
uv run atlas-prompts-eval
```
The live evaluation requires a valid `ATLAS_API_KEY` and makes billable model
requests. It exits unsuccessfully if accuracy is below 80%, mean latency exceeds
30 seconds, or estimated total cost exceeds $0.10.

## Single-container deployment
Copy `.env.example` to `.env` and set `ATLAS_ACCESS_TOKEN` to a private token.
Set `ATLAS_API_KEY` to enable OpenAI-backed answers and summaries. Build and
start the API and production web client together with:
```bash
docker compose up --build
```
Open `http://localhost:8001`; FastAPI serves the built React app and API from
the same origin. Set `ATLAS_PORT` in `.env` if host port 8001 is already in use.
Terminate HTTPS at a trusted reverse proxy when exposing the service beyond
local development.

## Test and lint
```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
```
In `web/`, run `npm run build`, `npm run lint`, and `npm test`. The production
build enforces TypeScript compilation, Vitest coverage floors (60% statements,
functions, and lines; 50% branches), WCAG 2.1 A/AA axe checks for the live
streaming conversation, and a 250 KiB gzip budget for initial JavaScript and
CSS. It also fails if Vite does not emit lazy-loaded chunks.

## Architecture
_Placeholder._ `src/atlas/` holds one package; modules arrive as the project grows:
`models/` (Day 2), `ingest/` (Day 3), `api/` (Day 4), `agents/` (later).