# Cost-Optimized LLM Router

A local-first architecture-question assistant that routes prompts across Ollama and Google Gemini models. The UI shows separate scrollable thinking and response sections, the selected route, model, fallback state, latency, input/output/thought token usage, thinking ratio, and configurable cost estimates.

## What is included

- Python/FastAPI backend with local accounts and per-user SQLite request history.
- React/Vite playground, model settings, request history, metrics, and a six-case judged benchmark.
- Ollama cheap/classifier model and local 9B fallback; Google Gemini API and Vertex AI adapters.
- Manual tier/provider overrides and an Auto mode with a local classifier plus deterministic fallback rules.
- Cross-platform Makefile tasks and a native PowerShell launcher for Windows.
- Multi-stage backend/frontend container builds and an optional local Docker Compose setup.
- A concurrent load-test utility for repeatable throughput/latency measurements.

The approved scope is local-first. Actual Cloud Run deployment is deferred; the cloud architecture and grading implications are documented in [the project report](docs/architecture-project.md) and [the traceability matrix](docs/traceability.md).

## Quick start

### Prerequisites

- Python 3.11 or newer.
- Node.js 20 or newer with npm.
- Ollama for local inference. The defaults are `qwen3.5:4b-CC` and `bonsai-2:9b-CC`.
- Google credentials are optional for local-only use; they are needed for GCP model calls.

### Windows PowerShell

From `final-project`:

```powershell
.\scripts\dev.ps1 install
.\scripts\dev.ps1 run
```

### GNU Make (Windows, Linux, or macOS)

From `final-project`:

```text
make install
make run
```

The PowerShell launcher does not require GNU Make. The local development services use `http://127.0.0.1:5174` (frontend) and `http://127.0.0.1:8001` (backend); both ports can be overridden with `FRONTEND_PORT` and `BACKEND_PORT`.

Open the frontend and create a local account. API documentation is available at `http://127.0.0.1:8001/docs`.

## Useful commands

Run from `final-project`:

| Command | Purpose |
|---|---|
| `make install` | Create the backend virtual environment and install backend/frontend dependencies. |
| `make run` | Start the backend and frontend together; press Ctrl+C to stop. |
| `make test` | Run backend tests and build the frontend for production. |
| `make benchmark` | Sign in and run the labeled benchmark from the command line. |
| `make load-test` | Measure throughput/latency (default 6 requests at concurrency 2). |

PowerShell equivalent: `.\scripts\dev.ps1 install`, `run`, `test`, `benchmark`, or `load-test`.

Adjust the load test with `make load-test LOAD_REQUESTS=12 LOAD_CONCURRENCY=3`. It sends repeated requests to the running app and saves them in the signed-in user's history.

## Configuration and privacy

`make install` creates `backend/.env` from the example and generates a local session secret. Keep this file private. Provider credentials are backend-only; the React settings page never receives API keys. Non-secret model IDs, provider defaults, and pricing are stored in SQLite and can be changed in Settings.

GCP prices are not prefilled. Add verified USD-per-million-token rates in Settings before treating cost and savings estimates as meaningful. Local Ollama is shown as zero provider/API charge; hardware and electricity are excluded.

Request and response history is stored locally in `backend/data/router.db` and can be exported or deleted in the UI. Do not expose this development app to the public internet.

## Guides

- [User guide](docs/user-guide.md)
- [Administrator guide](docs/admin-guide.md)
- [Architecture and project report](docs/architecture-project.md)
- [Evaluation report](docs/evaluation-report.md)
- [Project requirement traceability](docs/traceability.md)
- [Video demonstration URL](https://drive.google.com/file/d/1b9W6rMZjZWePisdBf9qSa7ljKG6WJj8j/view?usp=sharing)