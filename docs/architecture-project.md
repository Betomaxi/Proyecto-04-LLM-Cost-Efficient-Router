# Project Report: Cost-Optimized LLM Router

## 1. Executive summary

This project demonstrates a local-first model router for infrastructure and software-architecture questions. It classifies request complexity, chooses an appropriate provider/model, records the decision, and allows a user to compare routing quality and estimated cost.

The application is intentionally not a production Cloud Run deployment. The approved scope keeps SQLite and Ollama local; a Cloud Run reference architecture is described below, but durable cloud storage, a reachable hosted Ollama service, deployment automation, and cloud operations remain future work.

## 2. Use case and boundaries

**Primary user:** a course participant exploring infrastructure architecture and cost trade-offs.

**Supported input:** a text prompt. File uploads, images, streaming output, multi-turn conversation state, and public multi-tenant deployment are out of scope for this version.

| Workload class | Example | Intended route |
|---|---|---|
| Cheap | “What is a health check endpoint?” | Local Ollama 1–4B |
| Medium | Compare database options and explain their trade-offs. | Local Ollama 9B or configured low-cost GCP model |
| Premium | Design a multi-cloud system with security, scaling, failover, and cost constraints. | GCP Gemini premium |

The user can choose Auto or manually override the tier and provider on each request. When a GCP call fails, the router attempts the local 9B model and explicitly marks the response as degraded. If that local model is unavailable, the request fails visibly.

## 3. Architecture

```mermaid
flowchart LR
    U[User] --> UI[React + Vite]
    UI -->|HTTP, signed session cookie| API[FastAPI]
    API --> AUTH[Local account and request validation]
    AUTH --> ROUTER[Routing coordinator]
    ROUTER -->|Auto| CLASS[Ollama 1-4B complexity classifier]
    CLASS -->|Unavailable or invalid JSON| RULES[Deterministic heuristic]
    ROUTER -->|Manual tier overrides Auto result| SELECT[Provider/model selection]
    RULES --> SELECT
    SELECT --> CHEAP[Ollama cheap model]
    SELECT --> MID[Ollama 9B or GCP low-cost model]
    SELECT --> PREMIUM[Vertex AI or Gemini API premium model]
    PREMIUM -->|Provider/quota failure| FALLBACK[Ollama 9B degraded fallback]
    CHEAP --> STORE[(SQLite)]
    MID --> STORE
    PREMIUM --> STORE
    FALLBACK --> STORE
    STORE --> HISTORY[Per-user history and metrics]
    HISTORY --> UI
    UI -->|Benchmark mode only| JUDGE[Selected local/GCP judge model]
    JUDGE --> STORE
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| React UI | Prompt entry, route controls, explanations, saved history, model settings, metrics, and benchmark results. |
| FastAPI | Authentication, validation, routing, provider calls, history, settings, exports, and benchmark APIs. |
| Router | Resolves Auto/manual tier and provider; applies configured model IDs; invokes fallback on GCP provider errors. |
| Ollama adapter | Local classifier and local answer generation. |
| Google GenAI adapter | Gemini API and Vertex AI generation using backend credentials. |
| SQLite | Local users, shared application settings, request/response history, benchmark runs, and judge metadata. |
| Load-test utility | Generates concurrent requests and reports successful throughput and latency percentiles. |

### Data flow

1. The browser sends a validated text prompt with tier/provider choices.
2. FastAPI checks the signed local session and prompt limits.
3. Auto mode asks the configured local 1–4B model for a JSON tier/reason. Invalid output or an unavailable classifier triggers deterministic rules. A manual tier skips classification.
4. The router selects a provider from the per-tier default or request override, then resolves the configured model ID.
5. A GCP error triggers a local 9B attempt; the requested route and actual provider/model are retained separately.
6. The answer, decision metadata, token usage, latency, estimated cost, status, and timestamp are written to SQLite.
7. Benchmark mode sends each labeled answer to the selected judge model and stores score, rationale, provider, model, cost estimate, and judging timestamp.

## 4. Routing rules and model tiers

### Defaults

| Tier | Default provider | Default model ID |
|---|---|---|
| Cheap and Auto classifier | Ollama | `qwen3.5:4b-CC` |
| Medium and GCP-failure fallback | Ollama | `bonsai-2:9b-CC` |
| GCP cheap | Vertex AI/Gemini API, configurable | `gemini-3.5-flash-lite` |
| GCP medium | Vertex AI/Gemini API, configurable | `gemini-3.5-flash-lite` |
| GCP premium and default judge | Vertex AI/Gemini API, configurable | `gemini-3.8-flash` |

Model IDs are defaults, not guarantees of current provider availability. Verify them against the local Ollama catalog or GCP project before use.

### Auto classifier and deterministic fallback

The local classifier returns `cheap`, `medium`, or `premium` with a brief explanation. On classifier network failure, malformed JSON, or invalid tier, the fallback rules select:

- Premium for configured complex-design/trade-off keywords or prompts longer than 1,800 characters.
- Medium for configured design/comparison/implementation keywords or prompts longer than 60 words.
- Cheap otherwise.

The heuristic reason is saved with the request. This fallback does not call a paid classifier API.

### Fallback and override semantics

- `provider=auto` uses the provider default configured for the routed tier.
- A manual provider selection overrides that tier default.
- GCP provider failures are retried once on local Ollama 9B, for any requested GCP tier. The answer is labeled as degraded and records both the original route and actual model.
- Selecting local Ollama for a premium request uses the configured local 9B model and is labeled degraded because no local premium model is configured.
- If local generation fails, the API returns an error and persists a failed request record.
- This is a local runtime fallback. A deployed Cloud Run service cannot reach Ollama on a developer laptop.

## 5. Data and API

### Local data model

- `users`: normalized username, salted scrypt password hash, creation time.
- `app_settings`: model IDs, provider-by-tier defaults, pricing map, and judge selection.
- `request_history`: prompt/response/thinking text, requested/routed/effective tier, requested/effective provider, model, route/fallback explanation, input/output/thought token usage, billable output token total, thinking ratio, latency, estimated cost, status, and timestamp.
- `benchmark_runs`: selected judge model/provider, run totals, routing accuracy, and timestamps.
- `benchmark_results`: expected/routed tier, judge thoughts and token counts, judge score/rationale/provider/model/cost/timestamp for each test case.

The database is a local demo store, not a shared production database. History export and deletion are scoped to the signed-in user. Settings are shared by local demo accounts.

### Main endpoints

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | Local account/session lifecycle. |
| `POST /api/chat` | Route and answer one prompt. |
| `GET /api/history`, `DELETE /api/history`, `DELETE /api/history/{id}`, `GET /api/history/export` | Per-user history, deletion, and CSV export. |
| `GET /api/settings`, `PATCH /api/settings` | Read/update non-secret model IDs, providers, rates, and judge selection. |
| `GET /api/metrics` | Local request, latency, cost, fallback, and benchmark summary. |
| `POST /api/benchmarks/run`, `GET /api/benchmarks/latest` | Execute/retrieve the labeled judge benchmark. |
| `GET /api/health` | Basic service liveness. |

## 6. Cost model and KPIs

GCP rates are user-configured per model in USD per million input/output tokens:

`estimated request cost = (input tokens × input rate + (response output tokens + thought tokens) × output rate) / 1,000,000`

Thought tokens and thought text are separately persisted, and thought tokens are added to response output tokens for GCP cost estimates because reasoning tokens are billable output. The UI's thinking ratio is `thought tokens / (response output tokens + thought tokens) × 100`. When a GCP provider does not return a thought-token count, the cost is left unknown instead of silently omitting potentially billable tokens. Ollama remains zero provider/API charge; hardware and electricity are excluded. Judge generations are also persisted on their benchmark result and included in token/cost metrics.

Local Ollama calls are reported as zero provider/API charge when usage counts exist. Hardware, electricity, Google taxes, discounts, and invoice adjustments are not included. Missing token counts or missing rates produce an unknown estimate rather than a fabricated price.

| KPI | Definition in this application |
|---|---|
| Routing accuracy | Correct Auto-routed tiers / labeled benchmark cases. Manual requests are excluded. |
| Cost savings | `100 × (1 − routed answer estimate / all-premium estimate)` on labeled cases, using observed token counts as a comparison approximation. |
| Latency | End-to-end request time; dashboard reports mean and p95. Load-test CLI reports mean, p50, and p95. |
| Throughput | Successful load-test API responses per elapsed second at the selected concurrency. |
| Cost per 1,000 requests | Sum of known request and judge estimates divided by completed requests, multiplied by 1,000. |
| Routing Efficiency Score | `routing accuracy (%) × cost savings (%) ÷ 100`, a 0–100-style combined score. |

Judge costs are included in estimated total cost when token usage and model rates are available. Savings compare answer-generation routes and exclude judge overhead. Cost coverage is reported because unpriced calls cannot be compared honestly.

## 7. Evaluation design

The built-in labeled benchmark contains six short, medium, and complex infrastructure prompts. Each benchmark run routes prompts in Auto mode and invokes the chosen judge provider/model for each successful answer. A judge error is recorded per case and does not masquerade as a score.

The benchmark is useful for a course demonstration, not a statistically representative evaluation. Add more prompts and human ratings before drawing broad quality conclusions. See [the evaluation report](evaluation-report.md) for what was actually executed in this workspace.

## 8. Packaging, security, and operations

- Backend and frontend have separate multi-stage Dockerfiles. The backend runtime uses a non-root account.
- Optional `compose.yaml` keeps SQLite on a named volume and expects Ollama on the host. It is a local convenience, not a cloud topology.
- `make test` runs backend tests and a frontend production build. No automatic cloud deployment pipeline is included in this local-first implementation.
- Session cookies are signed, passwords use salted scrypt hashes, inputs are length-limited, and provider credentials remain backend-only.
- This is a local course demo: no rate limiting, email verification, production identity provider, CSRF token strategy for public deployment, managed secrets, distributed database, or external monitoring is configured.
- Request/response content is intentionally persisted in the user's SQLite history. Operational output should not be treated as a substitute for access controls on the local machine.

## 9. Future GCP reference topology (not deployed)

For a future Cloud Run deployment, use a managed database such as Cloud SQL, Secret Manager for credentials, Vertex AI or Gemini APIs, Cloud Logging/Monitoring, an authenticated HTTPS entry point, concurrency/min-instance tuning, and a separately hosted reachable Ollama service if local-model fallback is required. Cloud Run ephemeral local storage must not be used for durable SQLite data. Add a deployment pipeline and container vulnerability scanning before exposing the service.

## 10. Known scope gaps

The assignment brief lists serverless deployment, deployment CI/CD, vulnerability scanning, and several managed-serving experiments. They are intentionally documented as future work under the approved local-first scope. See [traceability](traceability.md) for the item-by-item status.
