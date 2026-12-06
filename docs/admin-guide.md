# Administrator Guide

## 1. Requirements

- Windows, Linux, or macOS.
- Python 3.11+ and Node.js 20+ with npm.
- Ollama for local models; GCP access is optional.
- GNU Make for `make` commands. On Windows, the provided PowerShell launcher avoids this dependency.

Model memory requirements vary with Ollama build, quantization, context size, and CPU/GPU offload. Check `ollama show <model>` and leave runtime headroom beyond the model artifact size; this workspace's exact GPU/VRAM capacity has not been certified.

## 2. Install and start

From `final-project`:

```powershell
.\scripts\dev.ps1 install
.\scripts\dev.ps1 run
```

Or with GNU Make:

```text
make install
make run
make test
```

The installer creates `backend/.venv`, installs React dependencies, creates `backend/.env` if missing, and generates a local session secret. Keep `.env` private; it is ignored by Git.

Development ports default to backend `8001` and frontend `5174`. Override them with `BACKEND_PORT` and `FRONTEND_PORT` in the launching environment. The launcher configures the Vite API proxy and local CORS origins together.

## 3. Local model setup

The application defaults to:

```powershell
ollama pull qwen3.5:4b-CC
ollama pull bonsai-2:9b-CC
```

Ensure the Ollama service is running and accessible at `http://localhost:11434`, or set `OLLAMA_BASE_URL` in `backend/.env`. Model identifiers can be changed in **Settings** or in the backend environment file:

| Variable / setting | Purpose |
|---|---|
| `OLLAMA_CHEAP_MODEL` | Local cheap tier and Auto classifier. |
| `OLLAMA_MEDIUM_MODEL` | Local medium tier and GCP-failure fallback. |
| `GCP_CHEAP_MODEL` | Default GCP cheap model. |
| `GCP_MEDIUM_MODEL` | Default GCP medium model. |
| `GCP_PREMIUM_MODEL` | Default premium model and default judge. |

New databases use the `-CC` defaults. Existing SQLite databases with the previous built-in model IDs are migrated once; custom model IDs are preserved.

## 4. Configure Google providers

### Gemini API

Set `GOOGLE_API_KEY` in `backend/.env`. Keep it out of source control and browser settings.

### Vertex AI

Set `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`, and configure Application Default Credentials for the local process. Grant only the required Vertex AI permissions.

The Settings page reports whether the API key/project is configured; it never returns secret values. Verify that each model ID is available in the chosen account/region. GCP quota, billing, model availability, and network failures trigger the configured local 9B fallback. The application cannot query a promotional credit balance directly; billing/quota errors and provider errors are the detectable signals.

## 5. Configure routing and pricing

In **Settings**:

- Set the provider default separately for Cheap, Medium, and Premium.
- Update model IDs; the UI allows non-secret configuration only.
- Choose judge provider/model. Benchmark results retain judge model, provider, and timestamp.
- Enter pricing by exact model ID as USD per million input/output tokens. Example:

```json
{
  "gemini-2.5-flash-lite": {
    "input_per_million": 0.1,
    "output_per_million": 0.4
  }
}
```

These example numbers are illustrative only; replace them with verified current prices. The application does not ship authoritative GCP prices.

## 6. Data, backup, and privacy

- Default database: `backend/data/router.db`.
- Local Docker Compose database: Docker named volume `router-data`.
- User history includes raw prompts, answers, and returned thinking text and can be exported/deleted by that user.
- Benchmark judge metadata, thinking text, and thought-token usage persist separately from request history.
- To back up the local database, stop the backend and copy `backend/data/router.db` to a protected location. Protect backups as sensitive data.
- The app uses signed local session cookies and salted scrypt password hashes. It has no production identity provider, rate limiting, or hardened public-ingress configuration. Bind it to localhost and do not expose the development server to the internet.

## 7. Docker (optional local setup)

First run installation to create `backend/.env`, then from `final-project`:

```text
docker compose up --build
```

Open `http://localhost:8080`. The containers use a persistent named database volume and connect to Ollama on the host through `host.docker.internal`; on Linux, Docker's `host-gateway` mapping is configured in Compose. Ensure the Ollama service accepts connections from Docker. Stop the stack with Ctrl+C and `docker compose down`; the named volume is retained unless explicitly removed.

The backend image is multi-stage and runs as a non-root user. The frontend image builds static assets and serves them with Nginx. A vulnerability scan is not configured in this local project.

## 8. Verification and evaluation commands

```text
make test
make benchmark
make load-test LOAD_REQUESTS=6 LOAD_CONCURRENCY=2
```

The benchmark requires a local account and a reachable answer/judge provider. The load test prompts for account credentials and sends repeated prompts to the configured router; it adds entries to that account's history and may incur GCP charges. Start the app first.

The backend API docs are available at `http://127.0.0.1:8001/docs` in the default development setup.

## 9. Troubleshooting

| Symptom | Check |
|---|---|
| Classifier unavailable | Confirm Ollama is running and `OLLAMA_BASE_URL` is reachable. Auto mode falls back to heuristics. |
| Local generation fails | Confirm the exact model ID with `ollama list` and pull it if absent. |
| GCP response falls back to Ollama | Check GCP credentials, project/region, model access, quota, billing, and network. Fallback details appear in the response/history. |
| Cost appears unknown | Configure rates for the exact model ID and confirm provider token usage is returned. |
| Port bind conflict | Set `BACKEND_PORT` and/or `FRONTEND_PORT`, then restart both services. |
| Docker cannot reach Ollama | Verify the host Ollama service and host-gateway address. Local native mode is the recommended demo path. |

## 10. Cloud deployment remains future work

The local SQLite database and laptop Ollama endpoint are not suitable for scaled Cloud Run deployment. A future deployment needs Cloud SQL or another durable database, Secret Manager, Cloud Logging/Monitoring, an authenticated HTTPS gateway, deployment CI/CD, and an Ollama endpoint reachable from the cloud if local fallback is required.
