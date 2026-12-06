import {
  Activity,
  ArrowDownToLine,
  ArrowRight,
  BrainCircuit,
  Check,
  CircleHelp,
  Gauge,
  Layers3,
  LoaderCircle,
  LogOut,
  MessageSquareText,
  Settings2,
  ShieldCheck,
  Sparkles,
  Trash2,
  UserRound,
  Zap,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { api, ApiError } from "./api";
import type {
  BenchmarkRun,
  ConcreteProvider,
  ConcreteTier,
  Metrics,
  Provider,
  RequestRecord,
  Settings,
  Tier,
  User,
} from "./types";

type View = "playground" | "experiments" | "settings";

const tiers: Tier[] = ["auto", "cheap", "medium", "premium"];
const providers: Provider[] = ["auto", "ollama", "vertex_ai", "gemini_api"];
const tierNames: Record<Tier, string> = {
  auto: "Auto route",
  cheap: "Cheap · local 1–4B",
  medium: "Medium · local 9B / GCP",
  premium: "Premium · Gemini",
};
const providerNames: Record<Provider, string> = {
  auto: "Tier default",
  ollama: "Local · Ollama",
  vertex_ai: "GCP · Vertex AI",
  gemini_api: "GCP · Gemini API",
};

function formatCost(value: number | null | undefined): string {
  return value == null ? "Not configured" : `$${value.toFixed(6)}`;
}

function percent(value: number | null | undefined): string {
  return value == null ? "—" : `${(value * 100).toFixed(1)}%`;
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString();
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState<View>("playground");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    api<{ user: User | null }>("/api/auth/me")
      .then(({ user: current }) => setUser(current))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  const logout = async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      setUser(null);
      setView("playground");
    } catch (error) {
      setNotice(errorMessage(error));
    }
  };

  if (loading) {
    return <LoadingScreen label="Starting your workspace…" />;
  }
  if (!user) {
    return <AuthScreen onAuthenticated={setUser} />;
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={() => setView("playground")}>
          <span className="brand-icon"><Layers3 size={19} /></span>
          <span>ROUTER<span className="brand-light">STUDIO</span></span>
        </a>
        <nav className="main-nav" aria-label="Main navigation">
          <NavButton active={view === "playground"} onClick={() => setView("playground")}>
            <MessageSquareText size={16} /> Playground
          </NavButton>
          <NavButton active={view === "experiments"} onClick={() => setView("experiments")}>
            <Activity size={16} /> Experiments
          </NavButton>
          <NavButton active={view === "settings"} onClick={() => setView("settings")}>
            <Settings2 size={16} /> Settings
          </NavButton>
        </nav>
        <div className="account">
          <span className="account-avatar"><UserRound size={15} /></span>
          <span className="account-name">{user.username}</span>
          <button className="icon-button" aria-label="Sign out" title="Sign out" onClick={logout}>
            <LogOut size={17} />
          </button>
        </div>
      </header>

      {notice && <div className="toast" role="status">{notice}<button onClick={() => setNotice("")}>×</button></div>}
      <main className="main-content">
        {view === "playground" && <Playground />}
        {view === "experiments" && <Experiments />}
        {view === "settings" && <SettingsPage />}
      </main>
      <footer className="app-footer">
        <span><span className="status-dot" /> Local-first workspace</span>
        <span>Prompts are stored in your local SQLite history</span>
      </footer>
    </div>
  );
}

function NavButton({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button className={`nav-button${active ? " active" : ""}`} onClick={onClick}>
      {children}
    </button>
  );
}

function LoadingScreen({ label }: { label: string }) {
  return <div className="loading-screen"><LoaderCircle className="spin" size={24} />{label}</div>;
}

function AuthScreen({ onAuthenticated }: { onAuthenticated: (user: User) => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await api<{ user: User }>(`/api/auth/${mode === "register" ? "register" : "login"}`, {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      onAuthenticated(result.user);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-layout">
      <section className="auth-story">
        <div className="brand brand-large">
          <span className="brand-icon"><Layers3 size={22} /></span>
          <span>ROUTER<span className="brand-light">STUDIO</span></span>
        </div>
        <div className="story-copy">
          <span className="eyebrow"><Sparkles size={14} /> COST-AWARE AI</span>
          <h1>Better answers.<br /><span>Right-sized models.</span></h1>
          <p>Explore transparent model routing across local Ollama and Google Cloud models.</p>
        </div>
        <div className="story-foot"><ShieldCheck size={16} /> Local history · Your API keys stay on the backend</div>
      </section>
      <section className="auth-panel">
        <form className="auth-card" onSubmit={submit}>
          <span className="eyebrow">YOUR WORKSPACE</span>
          <h2>{mode === "login" ? "Welcome back" : "Create an account"}</h2>
          <p className="muted">{mode === "login" ? "Sign in to continue to your router." : "Create a local account for private request history."}</p>
          {error && <div className="alert alert-error" role="alert">{error}</div>}
          <label className="field-label" htmlFor="username">Username</label>
          <input id="username" value={username} onChange={(event) => setUsername(event.target.value)} minLength={3} maxLength={64} autoComplete="username" required />
          <label className="field-label" htmlFor="password">Password</label>
          <input id="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={8} maxLength={128} autoComplete={mode === "login" ? "current-password" : "new-password"} required />
          <button className="button button-primary full-width" type="submit" disabled={busy}>
            {busy ? <LoaderCircle className="spin" size={16} /> : null}
            {mode === "login" ? "Sign in" : "Create local account"} <ArrowRight size={16} />
          </button>
          <div className="auth-switch">
            {mode === "login" ? "New here?" : "Already have an account?"}
            <button type="button" className="text-button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
              {mode === "login" ? "Create account" : "Sign in"}
            </button>
          </div>
          <p className="fine-print">Passwords are stored as salted hashes. This local demo is not intended for public internet exposure.</p>
        </form>
      </section>
    </div>
  );
}

function Playground() {
  const [prompt, setPrompt] = useState("");
  const [tier, setTier] = useState<Tier>("auto");
  const [provider, setProvider] = useState<Provider>("auto");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [items, setItems] = useState<RequestRecord[]>([]);
  const [history, setHistory] = useState<RequestRecord[]>([]);

  const loadHistory = useCallback(async () => {
    try {
      setHistory(await api<RequestRecord[]>("/api/history?limit=25"));
    } catch (caught) {
      setError(errorMessage(caught));
    }
  }, []);

  useEffect(() => { void loadHistory(); }, [loadHistory]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!prompt.trim() || busy) return;
    setBusy(true);
    setError("");
    try {
      const result = await api<RequestRecord>("/api/chat", {
        method: "POST",
        body: JSON.stringify({ prompt, tier, provider }),
      });
      setItems((current) => [...current, result]);
      setPrompt("");
      await loadHistory();
    } catch (caught) {
      setError(errorMessage(caught));
      await loadHistory();
    } finally {
      setBusy(false);
    }
  };

  const openHistory = (item: RequestRecord) => {
    setItems((current) => current.some((existing) => existing.id === item.id) ? current : [...current, item]);
  };

  const exportHistory = async () => {
    try {
      const response = await fetch("/api/history/export", { credentials: "include" });
      if (!response.ok) throw new ApiError("Could not export history.", response.status);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "router-history.csv";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  const clearHistory = async () => {
    if (!window.confirm("Delete all of your saved request history? This cannot be undone.")) return;
    try {
      await api("/api/history", { method: "DELETE" });
      setHistory([]);
      setItems([]);
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  return (
    <div className="workspace-grid">
      <aside className="sidebar">
        <div className="sidebar-heading">
          <div><span className="eyebrow">WORKSPACE</span><h2>Playground</h2></div>
          <span className="live-pill"><span className="status-dot" /> Ready</span>
        </div>
        <div className="route-hint">
          <div className="route-hint-icon"><Zap size={16} /></div>
          <div><strong>Auto is on by default</strong><p>A local model estimates complexity. You can override tier and provider per request.</p></div>
        </div>
        <div className="sidebar-heading history-heading">
          <div><span className="eyebrow">YOUR REQUESTS</span><h3>Recent history</h3></div>
          <span className="count-badge">{history.length}</span>
        </div>
        {history.length === 0 ? (
          <div className="empty-sidebar">Your saved requests will appear here.</div>
        ) : (
          <div className="history-list">
            {history.map((item) => (
              <button key={item.id} className="history-item" onClick={() => openHistory(item)}>
                <span className={`tier-marker tier-${item.routed_tier}`} />
                <span className="history-item-text">
                  <strong>{item.prompt}</strong>
                  <small>{tierNames[item.routed_tier]} · {formatDate(item.created_at)}</small>
                </span>
              </button>
            ))}
          </div>
        )}
        <div className="sidebar-actions">
          <button className="button button-quiet" onClick={exportHistory}><ArrowDownToLine size={15} /> Export CSV</button>
          <button className="button button-quiet danger-text" onClick={clearHistory}><Trash2 size={15} /> Clear history</button>
        </div>
      </aside>

      <section className="chat-column">
        <div className="page-heading">
          <div>
            <span className="eyebrow">MODEL ROUTER</span>
            <h1>Ask your architecture question</h1>
            <p>Start in Auto mode or select a specific tier and provider.</p>
          </div>
          <div className="privacy-chip"><ShieldCheck size={15} /> Private local history</div>
        </div>
        {error && <div className="alert alert-error" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}
        <div className="conversation">
          {items.length === 0 ? (
            <div className="welcome-card">
              <div className="welcome-icon"><MessageSquareText size={22} /></div>
              <h2>Route for the task, not the habit.</h2>
              <p>Try a short concept question, compare design options, or ask for a detailed architecture plan.</p>
              <div className="prompt-suggestions">
                {[
                  "What is a health check endpoint?",
                  "Compare Cloud Run and a VM for a small API.",
                  "Design a cost-aware LLM routing strategy with failover.",
                ].map((suggestion) => (
                  <button key={suggestion} onClick={() => setPrompt(suggestion)}>{suggestion}<ArrowRight size={14} /></button>
                ))}
              </div>
            </div>
          ) : (
            items.map((item) => <ResponseCard key={item.id} item={item} />)
          )}
          {busy && <div className="thinking-card"><LoaderCircle className="spin" size={17} /><span>Classifying and generating…</span></div>}
        </div>
        <form className="composer" onSubmit={submit}>
          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            placeholder="Describe the architecture question or task…"
            rows={3}
            maxLength={12000}
            required
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <div className="composer-controls">
            <div className="selector-group">
              <label>
                <span>COMPLEXITY</span>
                <select value={tier} onChange={(event) => setTier(event.target.value as Tier)}>
                  {tiers.map((value) => <option value={value} key={value}>{tierNames[value]}</option>)}
                </select>
              </label>
              <label>
                <span>PROVIDER</span>
                <select value={provider} onChange={(event) => setProvider(event.target.value as Provider)}>
                  {providers.map((value) => <option value={value} key={value}>{providerNames[value]}</option>)}
                </select>
              </label>
            </div>
            <button className="button button-primary send-button" type="submit" disabled={busy || !prompt.trim()}>
              {busy ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />}
              {busy ? "Working" : "Send prompt"}
            </button>
          </div>
          <div className="composer-foot"><span>Enter to send · Shift + Enter for a new line</span><span>{prompt.length.toLocaleString()} / 12,000</span></div>
        </form>
      </section>
    </div>
  );
}

function ResponseCard({ item }: { item: RequestRecord }) {
  return (
    <article className="response-card">
      <div className="user-prompt"><span className="prompt-avatar"><UserRound size={15} /></span><p>{item.prompt}</p></div>
      <div className="answer-block">
        {item.routed_tier !== "cheap" && (
          <section className="answer-section thinking-section">
            <div className="answer-title"><span className="answer-avatar thought-avatar"><BrainCircuit size={15} /></span><span>Model thinking</span></div>
            <pre className="thinking-text">{item.thoughts || "No separate thinking text was returned for this response."}</pre>
          </section>
        )}
        <section className="answer-section response-section">
          <div className="answer-title"><span className="answer-avatar"><Sparkles size={15} /></span><span>Model response</span></div>
          {item.status === "completed" ? <div className="answer-text">{item.response}</div> : <div className="alert alert-error">{item.error_message}</div>}
        </section>
        <div className="route-details">
          <div className="route-badges">
            <span className="routed-label">Routed to:</span>
            <span className={`badge tier-badge tier-${item.routed_tier}`}>{tierNames[item.routed_tier]}</span>
            {item.fallback_used && <span className="badge badge-warning">Degraded fallback</span>}
            <span className="badge provider-badge">{providerNames[item.effective_provider]}</span>
            <span className="model-label">{item.model}</span>
          </div>
          <div className="response-metrics">
            <span><Gauge size={13} /> {item.latency_ms.toFixed(0)} ms</span>
            <span>{formatCost(item.estimated_cost_usd)}</span>
            <span>Tokens: 
              {item.input_tokens ?? "—"} in / {item.output_tokens ?? "—"} out /{" "}
              {item.thought_tokens ?? "—"} thought /{" "}
              {item.thinking_ratio_percent == null ? "—" : item.thinking_ratio_percent.toFixed(1)} %
            </span>
          </div>
          <p className="route-reason"><CircleHelp size={13} />Router reasoning: {item.fallback_reason || item.route_reason}</p>
        </div>
      </div>
    </article>
  );
}

function Experiments() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [latest, setLatest] = useState<BenchmarkRun | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [judgeProvider, setJudgeProvider] = useState<ConcreteProvider>("vertex_ai");
  const [judgeModel, setJudgeModel] = useState("");

  const refresh = useCallback(async () => {
    const [currentMetrics, currentSettings, currentRun] = await Promise.all([
      api<Metrics>("/api/metrics"),
      api<Settings>("/api/settings"),
      api<BenchmarkRun | null>("/api/benchmarks/latest"),
    ]);
    setMetrics(currentMetrics);
    setSettings(currentSettings);
    setLatest(currentRun);
    setJudgeProvider(currentSettings.judge_provider);
    setJudgeModel(currentSettings.judge_model);
  }, []);

  useEffect(() => {
    refresh().catch((caught) => setError(errorMessage(caught)));
  }, [refresh]);

  const run = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const result = await api<BenchmarkRun>("/api/benchmarks/run", {
        method: "POST",
        body: JSON.stringify({ judge_provider: judgeProvider, judge_model: judgeModel }),
      });
      setLatest(result);
      setMessage(`Completed ${result.total_cases} labeled cases. Judge results are saved with provider, model, and timestamp.`);
      await refresh();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  };

  if (!metrics || !settings) return <LoadingScreen label="Loading experiment metrics…" />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div><span className="eyebrow">MEASURE BEFORE OPTIMIZING</span><h1>Experiments &amp; metrics</h1><p>Review routing outcomes, request cost estimates, latency, and benchmark quality.</p></div>
        <span className="privacy-chip"><Activity size={15} /> Local telemetry</span>
      </div>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {message && <div className="alert alert-success" role="status">{message}</div>}
      <div className="stat-grid">
        <StatCard label="Requests" value={String(metrics.total_requests)} detail={`${metrics.completed_requests} completed · ${metrics.failed_requests} failed`} icon={<MessageSquareText size={17} />} />
        <StatCard label="Average latency" value={metrics.avg_latency_ms == null ? "—" : `${metrics.avg_latency_ms.toFixed(0)} ms`} detail={`p95 ${metrics.p95_latency_ms == null ? "—" : `${metrics.p95_latency_ms.toFixed(0)} ms`}`} icon={<Gauge size={17} />} />
        <StatCard label="Known thinking tokens" value={metrics.total_thought_tokens.toLocaleString()} detail={`${metrics.known_thought_token_requests} measured generations · ${metrics.avg_thinking_ratio_percent == null ? "—" : `${metrics.avg_thinking_ratio_percent.toFixed(1)}%`} ratio`} icon={<BrainCircuit size={17} />} />
        <StatCard label="Estimated cost" value={formatCost(metrics.estimated_total_cost_usd)} detail={`${metrics.known_cost_requests} requests · ${metrics.known_judge_evaluations} judges priced`} icon={<Layers3 size={17} />} />
        <StatCard label="Fallbacks" value={String(metrics.fallback_requests)} detail={`${percent(metrics.fallback_rate)} of successful requests`} icon={<Zap size={17} />} />
      </div>
      <section className="panel">
        <div className="panel-heading"><div><span className="eyebrow">LABELED ROUTING SET</span><h2>Run benchmark</h2><p>Six architecture prompts are routed in Auto mode and individually evaluated by your chosen judge model.</p></div><span className="count-badge">6 cases</span></div>
        <div className="benchmark-controls">
          <label className="control-field"><span>JUDGE PROVIDER</span>
            <select value={judgeProvider} onChange={(event) => setJudgeProvider(event.target.value as ConcreteProvider)}>
              {(["ollama", "vertex_ai", "gemini_api"] as ConcreteProvider[]).map((provider) => <option key={provider} value={provider}>{providerNames[provider]}</option>)}
            </select>
          </label>
          <label className="control-field judge-model-field"><span>JUDGE MODEL ID</span><input value={judgeModel} onChange={(event) => setJudgeModel(event.target.value)} required /></label>
          <button className="button button-primary" onClick={run} disabled={busy || !judgeModel.trim()}>
            {busy ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />}{busy ? "Running benchmark…" : "Run & judge cases"}
          </button>
        </div>
        <div className="info-note"><CircleHelp size={15} /> Each benchmark call may use the judge provider/model in addition to the selected answer model. Judge usage can add cost and latency.</div>
      </section>
      {latest && (
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">LATEST RUN · #{latest.id}</span><h2>Benchmark results</h2><p>{latest.total_cases} cases · judged by {latest.judge_provider} / {latest.judge_model} · {formatDate(latest.completed_at)}</p></div><div className="benchmark-score"><strong>{percent(latest.routing_accuracy)}</strong><span>routing accuracy</span></div></div>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Case</th><th>Expected</th><th>Routed</th><th>Judge</th><th>Evaluation</th><th>Judged at</th></tr></thead>
              <tbody>{latest.results?.map((result) => <tr key={result.case_name}>
                <td>{result.case_name}</td><td><TierTag tier={result.expected_tier} /></td><td><TierTag tier={result.routed_tier} /></td>
                <td>{result.judge_score == null ? <span className="badge badge-warning">Failed</span> : <strong>{result.judge_score} / 5</strong>}</td>
                <td className="judge-rationale">{result.judge_rationale || result.judge_error || "—"}</td>
                <td>{result.judged_at ? formatDate(result.judged_at) : "—"}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </section>
      )}
      <section className="panel">
        <div className="panel-heading"><div><span className="eyebrow">PROVIDER BREAKDOWN</span><h2>Latency and cost by model</h2><p>Costs are estimates and require a configured per-model rate.</p></div></div>
        <div className="table-scroll">
          <table className="data-table"><thead><tr><th>Provider / model</th><th>Requests</th><th>Avg latency</th><th>Input</th><th>Output</th><th>Thought</th><th>Billable output</th><th>Thinking ratio</th><th>Known cost</th></tr></thead>
            <tbody>{Object.entries(metrics.by_model).length === 0 ? <tr><td colSpan={9} className="empty-cell">No completed model calls yet.</td></tr> : Object.entries(metrics.by_model).map(([name, row]) => <tr key={name}><td>{name}</td><td>{row.requests}</td><td>{row.avg_latency_ms == null ? "—" : `${row.avg_latency_ms.toFixed(0)} ms`}</td><td>{row.input_tokens.toLocaleString()}</td><td>{row.output_tokens.toLocaleString()}</td><td>{row.thought_tokens?.toLocaleString() ?? "—"}</td><td>{row.billable_output_tokens?.toLocaleString() ?? "—"}</td><td>{row.thinking_ratio_percent == null ? "—" : `${row.thinking_ratio_percent.toFixed(1)}%`}</td><td>{formatCost(row.cost)}</td></tr>)}</tbody>
          </table>
        </div>
      </section>
      <div className="kpi-grid">
        <div className="kpi-card"><span className="eyebrow">COST / 1K REQUESTS</span><strong>{formatCost(metrics.estimated_cost_per_1000_requests_usd)}</strong><p>Extrapolated from completed calls with known rates.</p></div>
        <div className="kpi-card"><span className="eyebrow">COST SAVINGS</span><strong>{metrics.cost_savings_percent == null ? "Configure rates" : `${metrics.cost_savings_percent.toFixed(1)}%`}</strong><p>Benchmark actual estimates vs. an all-premium baseline.</p></div>
        <div className="kpi-card"><span className="eyebrow">ROUTING EFFICIENCY</span><strong>{metrics.routing_efficiency_score == null ? "—" : metrics.routing_efficiency_score.toFixed(1)}</strong><p>Routing accuracy × cost savings ÷ 100.</p></div>
      </div>
      <div className="fine-print panel-footnote"><Check size={14} /> Throughput is measured in the benchmark/load-test workflow, not inferred from a single request.</div>
    </div>
  );
}

function StatCard({ label, value, detail, icon }: { label: string; value: string; detail: string; icon: ReactNode }) {
  return <div className="stat-card"><div className="stat-card-top"><span className="stat-icon">{icon}</span><span>{label}</span></div><strong>{value}</strong><small>{detail}</small></div>;
}

function TierTag({ tier }: { tier: ConcreteTier }) {
  return <span className={`badge tier-badge tier-${tier}`}>{tierNames[tier]}</span>;
}

function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [models, setModels] = useState<Record<string, string>>({});
  const [providerByTier, setProviderByTier] = useState<Record<ConcreteTier, ConcreteProvider>>({
    cheap: "ollama", medium: "ollama", premium: "vertex_ai",
  });
  const [pricingText, setPricingText] = useState("{}");
  const [judgeProvider, setJudgeProvider] = useState<ConcreteProvider>("vertex_ai");
  const [judgeModel, setJudgeModel] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api<Settings>("/api/settings").then((value) => {
      setSettings(value);
      setModels(value.models);
      setProviderByTier(value.provider_by_tier);
      setPricingText(JSON.stringify(value.pricing, null, 2));
      setJudgeProvider(value.judge_provider);
      setJudgeModel(value.judge_model);
    }).catch((caught) => setError(errorMessage(caught)));
  }, []);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSaved(false);
    try {
      const pricing: Settings["pricing"] = JSON.parse(pricingText);
      const value = await api<Settings>("/api/settings", {
        method: "PATCH",
        body: JSON.stringify({
          models,
          provider_by_tier: providerByTier,
          pricing,
          judge_provider: judgeProvider,
          judge_model: judgeModel,
        }),
      });
      setSettings(value);
      setSaved(true);
    } catch (caught) {
      setError(caught instanceof SyntaxError ? "Pricing must be valid JSON." : errorMessage(caught));
    } finally {
      setBusy(false);
    }
  };

  if (!settings) return <LoadingScreen label="Loading provider settings…" />;

  const modelFields: Array<{ key: string; label: string; hint: string }> = [
    { key: "ollama_cheap", label: "Ollama cheap / classifier", hint: "Local 1–4B model" },
    { key: "ollama_medium", label: "Ollama medium / fallback", hint: "Local 9B model" },
    { key: "gcp_cheap", label: "GCP cheap", hint: "Low-cost Gemini model ID" },
    { key: "gcp_medium", label: "GCP medium", hint: "Medium-cost Gemini model ID" },
    { key: "gcp_premium", label: "GCP premium / default judge", hint: "Premium Gemini model ID" },
  ];

  return (
    <div className="page-stack">
      <div className="page-heading"><div><span className="eyebrow">CONFIGURATION</span><h1>Provider settings</h1><p>Set model IDs, routing defaults, and pricing used by cost estimates.</p></div><span className="privacy-chip"><ShieldCheck size={15} /> Secrets stay backend-only</span></div>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {saved && <div className="alert alert-success" role="status">Settings saved in local SQLite.</div>}
      <form className="settings-form" onSubmit={save}>
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">MODEL CATALOG</span><h2>Model identifiers</h2><p>Model IDs are editable here or in the backend environment file.</p></div></div>
          <div className="model-grid">{modelFields.map((field) => <label key={field.key} className="control-field"><span>{field.label}</span><input value={models[field.key] ?? ""} onChange={(event) => setModels((current) => ({ ...current, [field.key]: event.target.value }))} required /><small>{field.hint}</small></label>)}</div>
        </section>
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">DEFAULT ROUTING</span><h2>Provider by tier</h2><p>Per-request controls in the playground can override these defaults.</p></div></div>
          <div className="defaults-grid">{(["cheap", "medium", "premium"] as ConcreteTier[]).map((tier) => <label key={tier} className="control-field"><span>{tierNames[tier]}</span><select value={providerByTier[tier]} onChange={(event) => setProviderByTier((current) => ({ ...current, [tier]: event.target.value as ConcreteProvider }))}>{(["ollama", "vertex_ai", "gemini_api"] as ConcreteProvider[]).map((provider) => <option value={provider} key={provider}>{providerNames[provider]}</option>)}</select></label>)}</div>
        </section>
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">EVALUATION</span><h2>Judge model</h2><p>Benchmark prompts are judged using this configurable provider/model. Normal chat is not judged.</p></div></div>
          <div className="judge-settings-grid">
            <label className="control-field"><span>JUDGE PROVIDER</span><select value={judgeProvider} onChange={(event) => setJudgeProvider(event.target.value as ConcreteProvider)}>{(["ollama", "vertex_ai", "gemini_api"] as ConcreteProvider[]).map((provider) => <option key={provider} value={provider}>{providerNames[provider]}</option>)}</select></label>
            <label className="control-field"><span>JUDGE MODEL ID</span><input value={judgeModel} onChange={(event) => setJudgeModel(event.target.value)} required /></label>
          </div>
        </section>
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">FINOPS</span><h2>Estimated model pricing</h2><p>Rates are USD per million input/output tokens. Verify rates with your provider. Missing rates are shown as “Not configured.” Local Ollama is estimated at $0 API charges; hardware costs are excluded.</p></div></div>
          <label className="control-field pricing-editor"><span>MODEL RATE MAP · JSON</span><textarea rows={7} value={pricingText} onChange={(event) => setPricingText(event.target.value)} spellCheck={false} placeholder={'{\n  "model-id": { "input_per_million": 0.1, "output_per_million": 0.4 }\n}'} /><small>Keys must exactly match a configured model ID.</small></label>
        </section>
        <section className="panel credentials-panel">
          <div><span className="eyebrow">BACKEND CREDENTIAL STATUS</span><h2>Provider readiness</h2><p>Credentials are read from the backend environment and never returned to the browser.</p></div>
          <div className="credential-statuses">
            <CredentialStatus label="Ollama" ready={true} detail={settings.ollama_base_url} />
            <CredentialStatus label="Gemini API" ready={settings.provider_credentials.gemini_api} detail={settings.provider_credentials.gemini_api ? "API key detected" : "Set GOOGLE_API_KEY in backend/.env"} />
            <CredentialStatus label="Vertex AI" ready={settings.provider_credentials.vertex_ai} detail={settings.provider_credentials.vertex_ai ? "Project configured; ADC must also be available" : "Set GOOGLE_CLOUD_PROJECT and configure ADC"} />
          </div>
        </section>
        <div className="settings-actions"><span className="fine-print">Settings are shared by local demo accounts. Never put API keys in this form.</span><button className="button button-primary" type="submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={16} /> : <Check size={16} />}{busy ? "Saving…" : "Save settings"}</button></div>
      </form>
    </div>
  );
}

function CredentialStatus({ label, ready, detail }: { label: string; ready: boolean; detail: string }) {
  return <div className="credential-status"><span className={`status-dot${ready ? "" : " status-dot-muted"}`} /><div><strong>{label}</strong><small>{detail}</small></div></div>;
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred.";
}
