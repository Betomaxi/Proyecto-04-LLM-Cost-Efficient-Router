# User Guide

## Sign in

1. Open the frontend URL printed by the development launcher (default `http://127.0.0.1:5174`).
2. Create a local username and password (minimum 8 characters) or sign in.
3. Each account sees only its own request history. Provider/model settings are shared by accounts on this local instance.

Accounts are local to the SQLite database. This is not a public sign-up service or production identity system.

## Ask a question

1. Enter a text-only architecture or infrastructure prompt.
2. Leave **Complexity** at **Auto route**, or select Cheap, Medium, or Premium.
3. Leave **Provider** at **Tier default**, or select Ollama, Vertex AI, or Gemini API.
4. Send the prompt. Auto mode uses the local 1–4B classifier; manual tier selection skips classification.

The response card shows separate, scrollable **Router thinking** and **Router response** sections. Its usage line displays input, response-output, thought tokens, and the thinking percentage. The percentage is thought tokens divided by response-output plus thought tokens. A **Degraded fallback** badge means a GCP route failed and Ollama 9B was used, or a premium request was explicitly sent to the local provider. The reason is shown below the route metadata.

If no local model is available, local requests fail visibly. A GCP call that fails attempts the configured local 9B model; if that also fails, the API records the failed request and returns an error.

## Manage history

- Open a recent item in the left panel to display it again.
- Select **Export CSV** to download your stored history.
- Select **Clear history** to delete your request/response history. This does not delete account settings or benchmark results.

Prompts, answers, and any returned thinking text are stored in local SQLite by design. Avoid sending content you do not want persisted.

## Run a benchmark

1. Open **Experiments**.
2. Choose the judge provider and model ID.
3. Select **Run & judge cases**.
4. Review the expected tier, actual Auto-routed tier, judge score/rationale, and judge timestamp/provider/model.

The benchmark sends six sample prompts through the current router and invokes the chosen judge for each successful answer. A GCP judge may incur additional API cost. Normal playground requests are not judged.

Routing accuracy is based on the labeled expected tier, not the judge score. Judge scores are subjective signals, not ground truth.

## Read metrics and configure rates

The experiment page reports request counts, mean/p95 latency, failures, fallback rate, thought-token totals and thinking ratio, known estimated costs, benchmark routing accuracy, cost savings, and the Routing Efficiency Score. Thought tokens are counted at the output rate in GCP estimates. If a cloud provider omits its thought-token usage, the estimate is marked unknown rather than excluding that billable usage.

GCP cost estimates remain “Not configured” until an administrator enters current model rates in **Settings**. Rates are USD per million tokens. Estimates are not billing records; local Ollama displays provider/API cost only and excludes hardware/electricity.

The cost-savings comparison uses the configured premium GCP model as the all-premium baseline and reuses observed token counts. Treat it as a comparison estimate, not a provider invoice.
