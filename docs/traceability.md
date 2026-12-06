# Assignment Requirement Traceability

| # | Brief component | Status in this implementation | Evidence / remaining work |
|---|---|---|---|
| 1 | Use case, inputs/outputs, limits, and KPIs | Implemented for the local demo | Architecture and evaluation reports define prompt scope, routing tiers, cost/latency/accuracy/throughput metrics. |
| 2 | At least three model tiers and infrastructure justification | Implemented with configurable model IDs | Local 1–4B, local 9B/GCP medium, and GCP premium adapters; pricing must be supplied by administrator. |
| 3 | Model Router pattern and query classification | Implemented | Local LLM classifier, deterministic heuristic fallback, manual override, route explanation, and GCP-to-local fallback. Speculative decoding and LLM-as-a-judge for normal chat are not enabled. |
| 4 | Docker and container security | Partially implemented | Multi-stage backend/frontend Dockerfiles; backend runtime is non-root and secrets are external. Vulnerability scanning is not configured or claimed as passed. |
| 5 | Serverless autoscaling | Deferred by approved scope | Cloud Run is a documented future topology. No Cloud Run deployment, autoscaling policy, warm instances, or cold-start test is included. |
| 6 | Full architecture diagram | Implemented as a local-first diagram | Mermaid diagram is in the architecture report. Cloud Run/Cloud SQL topology is future work. |
| 7 | Routing pipeline and experiments | Implemented, with measurement pending | Six labeled prompts, configurable judge per benchmark prompt, metrics, and concurrent load-test utility. Full benchmark/load measurements were not run in the smoke test. |
| 8 | Managed serving, embeddings, parallel model serving, concurrency | Partially implemented | Vertex AI and Gemini API adapters; concurrent load tool exists. Embedding classifier and parallel model comparison are not implemented. |
| 9 | CI/CD | Partial/local only | `make test` runs backend tests and production frontend build. No automated cloud deployment, secret provisioning, or deployment report is configured. |
| 10 | FinOps, cost savings, fee caps | Partially implemented | Token-based configurable estimates, cost-per-1k, all-premium comparison, and Routing Efficiency Score. No default GCP price list or enforceable spend cap is included. |
| 11 | Observability | Local demo metrics implemented | SQLite request/judge history and UI aggregates. Cloud Logging/Cloud Monitoring integration is deferred with cloud deployment. |
| 12 | Professional documentation | Implemented | README, user guide, admin guide, architecture/project report, evaluation report, and this traceability matrix. |

The source brief has “Project 4” in its heading but “Project 5” in the grading table. The user-approved local-first scope takes precedence for implementation. Items marked deferred/partial should be addressed before representing this as a full serverless/cloud rubric submission.
