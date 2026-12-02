import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
import { ForecastExplorer } from "./ForecastExplorer";

type Metric = "mae" | "rmse" | "r2";
type Period = "february" | "march";
type Model = {
  name: string;
  february: Record<Metric, number>;
  march: Record<Metric, number>;
  marchSamples: number;
};
type Review = {
  source: string;
  result: {
    rawRows: number;
    eligibleRows: number;
    diagnostics: {
      skew: number;
      lag1ResidualCorrelation: number;
      bins: { fitted: number; bias: number; sd: number; n: number }[];
    };
  };
  comparison: {
    februarySelection: string;
    marchLeader: string;
    selectionGapKw: number;
    selectionGainVsPersistenceKw: number;
    models: Model[];
  };
};
type Run = {
  id: string;
  state: string;
  mode: string;
  created_at: string;
  reason?: string;
};
type Dataset = {
  scope: string;
  start: string;
  endExclusive: string;
  source: string;
};
const labels = { mae: "MAE", rmse: "RMSE", r2: "R²" };
const modes = { compare: "History + calendar", history: "Demand history only" };

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api/" + path, options);
  if (!response.ok) throw Error(`Request failed (HTTP ${response.status}).`);
  return response.json();
}

function Results({ review, forecastPath }: { review: Review; forecastPath: string }) {
  const [period, setPeriod] = useState<Period>("march");
  const [metric, setMetric] = useState<Metric>("mae");
  const { comparison, result } = review;
  const rows = [...comparison.models].sort(
    (a, b) =>
      (metric === "r2" ? -1 : 1) * (a[period][metric] - b[period][metric]) ||
      a.name.localeCompare(b.name),
  );
  const hi = Math.max(...rows.map((row) => row[period][metric]), 0);
  const lo = Math.min(...rows.map((row) => row[period][metric]), 0);
  const fraction = (value: number) => ((value - lo) * 100) / (hi - lo || 1);
  const baseline = comparison.selectionGainVsPersistenceKw;
  const explanations = {
    mae: "MAE is mean absolute prediction error in kW. Lower is better. It gives each hourly error equal weight and can conceal rare large misses.",
    rmse: "RMSE is the square root of mean squared prediction error, in kW. Lower is better. Large misses receive more weight, so its ranking can differ from MAE.",
    r2: "R² is 1 − SSE/SST around this scoring period’s observed mean. Higher is better. Zero matches that mean benchmark; negative values are possible. It is not a percentage of causal explanation.",
  };
  return (
    <>
      <div className="cards">
        <div className="card">
          <span>Selected in February</span>
          <strong>{comparison.februarySelection}</strong>
          <p>Lowest February MAE</p>
        </div>
        <div className="card">
          <span>Exploratory March leader</span>
          <strong>{comparison.marchLeader}</strong>
          <p>
            {comparison.selectionGapKw === 0
              ? "Matches the selected model’s MAE"
              : `${comparison.selectionGapKw.toFixed(2)} kW below the selected model`}
          </p>
        </div>
        <div className="card">
          <span>Selected vs persistence</span>
          <strong>
            {Math.abs(baseline).toFixed(2)} kW{" "}
            {baseline >= 0 ? "lower" : "higher"}
          </strong>
          <p>March MAE · {rows[0].marchSamples} matched targets</p>
        </div>
      </div>
      <section className="panel">
        <div className="section-head">
          <div>
            <h2>Compare models</h2>
            <p>February selects the model. March is exploratory.</p>
          </div>
          <div className="filters">
            <label>
              Period
              <select
                value={period}
                onChange={(e) => setPeriod(e.target.value as Period)}
              >
                <option value="february">February</option>
                <option value="march">March</option>
              </select>
            </label>
            <label>
              Metric
              <select
                value={metric}
                onChange={(e) => setMetric(e.target.value as Metric)}
              >
                {Object.entries(labels).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        <p className="metric-help" aria-live="polite">{explanations[metric]} {period === "february" ? "696 common hourly targets across four expanding folds." : "722 common hourly targets, using a fixed January–February fit."}</p>
        <table>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col" className="bar-cell">
                Relative to zero
              </th>
              <th scope="col">
                {labels[metric]}
                {metric === "r2" ? "" : " · kW"}
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const value = row[period][metric],
                zero = fraction(0),
                end = fraction(value);
              return (
                <tr key={row.name}>
                  <th scope="row">
                    {row.name}
                    {row.name === comparison.februarySelection && (
                      <small className="marker">Feb pick</small>
                    )}
                  </th>
                  <td className="bar-cell">
                    <div className="bar" aria-hidden="true">
                      <i
                        style={{
                          left: `${Math.min(zero, end)}%`,
                          width: `${Math.abs(end - zero)}%`,
                        }}
                      />
                    </div>
                  </td>
                  <td>{value.toFixed(metric === "r2" ? 3 : 2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
      <ForecastExplorer path={forecastPath} selected={comparison.februarySelection} leader={comparison.marchLeader} models={comparison.models.map(m => m.name)} />
      <details className="panel">
        <summary>How to interpret these differences</summary>
        <p>The same scoring hours make comparisons fair within this study. The February-selected model and the lowest March error answer different questions: March had already been explored, so it is a development assessment.</p>
        <p>The displayed kW gap is a descriptive performance difference. No significance test or confidence interval was computed. Practical value depends on operating decisions and the cost of overprediction versus underprediction; those costs were not measured.</p>
        <p>Training fit describes the data used to estimate a model. Forward prediction errors assess later labels. Reopening the saved March blocks does not provide a new independent test.</p>
      </details>
      <details className="panel">
        <summary>History OLS diagnostics</summary>
        <p>These are January–February training residuals for the history-only OLS model, not uncertainty intervals. Skew, changing residual spread and serial structure limit conventional independent-error inference. Coefficients describe predictive association, not causal effects.</p>
        <p>
          {result.rawRows.toLocaleString()} readings ·{" "}
          {result.eligibleRows.toLocaleString()} eligible with 24 hours of
          history
        </p>
        <p>
          Training residual skew {result.diagnostics.skew.toFixed(2)} · lag-one
          correlation {result.diagnostics.lag1ResidualCorrelation.toFixed(3)}
        </p>
        <table>
          <thead>
            <tr>
              <th>Mean fit · kW</th>
              <th>Mean error · kW</th>
              <th>SD · kW</th>
            </tr>
          </thead>
          <tbody>
            {result.diagnostics.bins.map((bin) => (
              <tr key={bin.fitted}>
                <td>{bin.fitted.toFixed(1)}</td>
                <td>{bin.bias.toFixed(1)}</td>
                <td>{bin.sd.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  );
}

function App() {
  const [data, setData] = useState<Dataset>();
  const [reference, setReference] = useState<Review>();
  const [review, setReview] = useState<Review>();
  const [runs, setRuns] = useState<Run[]>([]);
  const [id, setId] = useState("");
  const [mode, setMode] = useState<keyof typeof modes>("compare");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Dataset>("dataset")
      .then(setData)
      .catch((e) => setError(e.message));
    api<Review>("reference")
      .then(setReference)
      .catch((e) => setError(e.message));
    api<Run[]>("runs")
      .then(setRuns)
      .catch((e) => setError(e.message));
  }, []);
  async function openRun(runId: string) {
    setBusy(true);
    setError("");
    try {
      const next = await api<Review>(`runs/${runId}/review`);
      setReview(next);
      setId(runId);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function runComparison() {
    if (!data) return;
    setBusy(true);
    setError("");
    try {
      const run = await api<Run>("runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: crypto.randomUUID(),
          mode,
          start: data.start,
          endExclusive: data.endExclusive,
        }),
      });
      setReview(await api<Review>(`runs/${run.id}/review`));
      setId(run.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      try {
        setRuns(await api<Run[]>("runs"));
      } catch (e) {
        setError((e as Error).message);
      }
      setBusy(false);
    }
  }
  const current = review ?? reference;
  return (
    <>
      <header className="top">
        <div className="wrap header-inner">
          <span>Statistical Modelling / BMSCE</span>
          <a href="#history">Run history</a>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <div>
            <p className="eyebrow">Norwegian dairy · electric boiler</p>
            <h1>Dairy demand workbench</h1>
            <p>One-hour-ahead power forecasts · January–March 2024</p>
          </div>
          <p className="source" aria-live="polite">
            {id
              ? `Saved run · ${id.slice(0, 8)}`
              : reference
                ? "Submission reference"
                : "Loading reference…"}
          </p>
        </div>
        <details className="panel overview" id="methodology">
          <summary>Statistical question, models and limitations</summary>
          <p>Can prior hourly demand and calendar information improve one-step electric-boiler power prediction beyond copying the previous reading? This study uses one public Norwegian dairy meter, January–March 2024, with no incident labels.</p>
          <p><strong>Preparation:</strong> 2,183 readings become 2,138 eligible targets after requiring the target and 24 consecutive previous clock labels. No imputation. Listed times are timezone-naive; actual meter publication latency is unverified.</p>
          <p><strong>Models:</strong> persistence, simple OLS, multiple OLS, standardized Ridge and a depth-4 regression tree. History-only mode compares five configurations; adding calendar inputs gives eight. Lag ranking, scaling and Ridge tuning use training data only. February pooled MAE selects the model; March assesses the fixed January–February refit.</p>
          <p><strong>Configuration:</strong> lags 1 and 24 plus two training-selected lags from 2, 3, 6 and 12; calendar adds daily sine/cosine and weekend. Ridge alpha is selected from 0.1, 10 and 100 on the last seven training days. Tree minimum leaf size is 16 and random seed is 7.</p>
          <p><strong>Scope:</strong> no statistical superiority, causal explanation, verified fault detection or energy-saving claim. April–May remains held. A shallow tree controls complexity but cannot guarantee transfer to another plant or season.</p>
        </details>
        <section className="panel controls" aria-busy={busy}>
          <label>
            Experiment
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as keyof typeof modes)}
            >
              {Object.entries(modes).map(([key, name]) => (
                <option key={key} value={key}>
                  {name}
                </option>
              ))}
            </select>
          </label>
          <button disabled={!data || busy} onClick={runComparison}>
            {busy ? "Working…" : "Run comparison"}
          </button>
          {id && (
            <button
              className="quiet"
              disabled={busy}
              onClick={() => {
                setReview(undefined);
                setId("");
                setError("");
              }}
            >
              View submission reference
            </button>
          )}
        </section>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {current && <Results key={id || "reference"} review={current} forecastPath={id ? `runs/${id}/forecast` : "reference/forecast"} />}
        <section className="panel" id="history">
          <h2>Run history</h2>
          <p className="history-help">Reopen a completed UUID to inspect its own saved results. PostgreSQL retains run state and summary; matching run folders retain prediction exports. Persistence preserves evidence, while reproducibility also depends on the input hash, protocol and software versions.</p>
          {runs.length === 0 ? (
            <p>Completed comparisons appear here.</p>
          ) : (
            <ul className="history">
              {runs.map((run) => (
                <li key={run.id}>
                  <span>
                    {run.created_at.slice(0, 16).replace("T", " ")} UTC ·{" "}
                    {modes[run.mode as keyof typeof modes]} ·{" "}
                    {run.id.slice(0, 8)}
                  </span>
                  {run.state === "COMPLETED" ? (
                    <button
                      className="quiet"
                      disabled={busy}
                      aria-label={`Open run ${run.id.slice(0, 8)}`}
                      onClick={() => openRun(run.id)}
                    >
                      Open run
                    </button>
                  ) : (
                    <span>{run.reason || run.state}</span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
        <footer>Dataset · {data?.source}</footer>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
