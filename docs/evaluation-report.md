# Evaluation Report

## 1. Verification environment

- OS: Windows.
- Python: 3.12.10.
- Node.js: 24.18.0.
- Local cheap/classifier model: `qwen3.5:4b-CC`.
- Local medium/fallback model: `bonsai-2:9b-CC`.
- GCP models: configured by model ID; no live GCP call was part of this verification.

## 2. Automated checks

The Windows GNU Make target `make -C final-project test` completed successfully:

- Backend: **12 tests passed**.
- Frontend: TypeScript check and Vite production build passed.
- The backend test run emitted one upstream AnyIO deprecation warning from Starlette's test client; no test failed.
- Load-test CLI help was verified. The concurrent workload itself was not run.

The browser UI rendered, account registration and authentication succeeded, and the frontend/backend HTTP endpoints returned successfully.

## 3. Minimal real-model smoke test

One authenticated Auto-mode text prompt (“What is a health check endpoint?”) was sent through the running local application after configuring the `-CC` models.

| Measure | Observed |
|---|---|
| Status | Completed |
| Routed tier | Cheap |
| Provider/model | Ollama / `qwen3.5:4b-CC` |
| Degraded fallback | No |
| End-to-end latency | 33,972.76 ms (approximately 34.0 seconds) |
| Response length | 882 characters |

This is a single local observation, not a latency guarantee or a statistically meaningful benchmark. It includes Auto classification and response generation. It is hardware/model-load dependent; the exact hardware profile was not recorded.

## 4. Built-in benchmark and load experiment

The app ships six labeled architecture prompts, with expected cheap/medium/premium tiers. Running **Experiments → Run & judge cases** routes those cases in Auto mode and invokes the selected judge for every successful answer. Each judge result stores provider, model, score/rationale, timestamp, and estimated cost when available.

No full judge benchmark was run for this verification, and no judge scores are reported. This avoids implying quality results without a completed provider-backed run. The project includes `make benchmark` for an explicit, user-triggered run.

The repeatable load utility accepts request count, concurrency, tier, provider, and prompt. It reports success/failure count, requests per second, mean latency, p50, and p95. No load test was run as part of the minimal smoke test.

## 5. Cost and quality interpretation

- No GCP rate card is preconfigured. Estimated GCP cost, cost savings, and Routing Efficiency Score remain unavailable until current per-model prices are entered in Settings.
- Local Ollama has zero provider/API charge in the report; local hardware and electricity are excluded.
- The all-premium baseline is an estimate based on observed token counts and the configured premium model's rates. It is not a billing report.
- Routing accuracy is evaluated only against labeled Auto-mode tiers. Human review remains necessary to determine whether the answer quality justifies the selected tier.
- Judge outputs are subjective and should be compared with human ratings before using them as quality ground truth.

## 6. Remaining measurements

For a complete course experiment, configure current GCP pricing and credentials, run the six-case benchmark with a selected judge, repeat at several concurrency levels, and record hardware/model warm-state. Compare Auto routing against an all-premium baseline and a manual-tier baseline. Keep raw results with provider/model IDs and timestamps; do not compare runs with changed prices or model versions without noting the change.
