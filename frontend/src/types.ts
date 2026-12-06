export type Tier = "auto" | "cheap" | "medium" | "premium";
export type ConcreteTier = Exclude<Tier, "auto">;
export type Provider = "auto" | "ollama" | "vertex_ai" | "gemini_api";
export type ConcreteProvider = Exclude<Provider, "auto">;

export interface User {
  id: number;
  username: string;
  created_at: string;
}

export interface RequestRecord {
  id: number;
  prompt: string;
  response: string;
  requested_tier: Tier;
  routed_tier: ConcreteTier;
  effective_tier: ConcreteTier;
  requested_provider: Provider;
  effective_provider: ConcreteProvider;
  model: string;
  route_reason: string;
  fallback_used: boolean;
  fallback_reason: string;
  input_tokens: number | null;
  output_tokens: number | null;
  thought_tokens: number | null;
  thoughts: string | null;
  billable_output_tokens: number | null;
  thinking_ratio_percent: number | null;
  latency_ms: number;
  estimated_cost_usd: number | null;
  status: "completed" | "error";
  error_message: string;
  created_at: string;
}

export interface Settings {
  models: Record<string, string>;
  provider_by_tier: Record<ConcreteTier, ConcreteProvider>;
  pricing: Record<string, { input_per_million: number; output_per_million: number }>;
  judge_provider: ConcreteProvider;
  judge_model: string;
  provider_credentials: { gemini_api: boolean; vertex_ai: boolean };
  ollama_base_url: string;
}

export interface Metrics {
  total_requests: number;
  completed_requests: number;
  failed_requests: number;
  fallback_requests: number;
  fallback_rate: number | null;
  avg_latency_ms: number | null;
  p95_latency_ms: number | null;
  known_cost_requests: number;
  total_thought_tokens: number;
  total_billable_output_tokens: number | null;
  known_thought_token_requests: number;
  avg_thinking_ratio_percent: number | null;
  known_judge_evaluations: number;
  estimated_judge_cost_usd: number | null;
  estimated_total_cost_usd: number | null;
  estimated_cost_per_1000_requests_usd: number | null;
  cost_coverage: number | null;
  by_model: Record<
    string,
    {
      requests: number;
      avg_latency_ms: number | null;
      cost: number | null;
      input_tokens: number;
      output_tokens: number;
      thought_tokens: number | null;
      billable_output_tokens: number | null;
      known_thought_token_requests: number;
      thinking_ratio_percent: number | null;
    }
  >;
  benchmark_cases: number;
  routing_accuracy: number | null;
  cost_savings_percent: number | null;
  routing_efficiency_score: number | null;
}

export interface BenchmarkResult {
  case_name: string;
  expected_tier: ConcreteTier;
  routed_tier: ConcreteTier;
  routing_correct: boolean;
  request: RequestRecord;
  judge_provider: ConcreteProvider;
  judge_model: string;
  judge_score: number | null;
  judge_rationale: string;
  judge_error: string;
  judge_cost_usd: number | null;
  judged_at: string | null;
}

export interface BenchmarkRun {
  id: number;
  total_cases: number;
  routing_accuracy: number | null;
  judge_provider: ConcreteProvider;
  judge_model: string;
  started_at: string;
  completed_at: string;
  results: BenchmarkResult[];
}
