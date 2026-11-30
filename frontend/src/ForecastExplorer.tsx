import { useEffect, useRef, useState } from "react";

type Point = { timestamp: string; actual: number; predicted: number; residual: number; absoluteError: number };
type Slice = {
  model: string; units: string; start: string; endExclusive: string;
  timestampConvention: string; evidence: string;
  coverage: { model: string; rows: number; first: string | null; last: string | null }[];
  expectedHours: number; missingHours: number; points: Point[];
};
const weeks = [
  ["2024-03-01", "2024-03-08", "March 1–7"],
  ["2024-03-08", "2024-03-15", "March 8–14"],
  ["2024-03-15", "2024-03-22", "March 15–21"],
  ["2024-03-22", "2024-03-29", "March 22–28"],
  ["2024-03-29", "2024-04-01", "March 29–31"],
];
// March clock slots, including the exclusive April 1 boundary; no timezone interpretation.
const slot = (timestamp: string) => (timestamp.slice(5, 7) === "04" ? 32 : Number(timestamp.slice(8, 10))) * 24 + Number(timestamp.slice(11, 13) || 0);
const signed = (value: number) => `${value > 0 ? "+" : ""}${value.toFixed(6)}`;
const reading = (p: Point) => `${p.timestamp} · observed ${p.actual.toFixed(6)} kW · predicted ${p.predicted.toFixed(6)} kW · residual ${signed(p.residual)} kW · absolute error ${p.absoluteError.toFixed(6)} kW`;

function TraceChart({ slice }: { slice: Slice }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [index, select] = useState(0);
  const { points } = slice;
  const point = points[index];
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || !point) return;
    const render = () => {
      const width = canvas.clientWidth, height = canvas.clientHeight;
      const ratio = window.devicePixelRatio || 1;
      canvas.width = width * ratio; canvas.height = height * ratio;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.scale(ratio, ratio);
      const left = 40, right = width - 12, top = 15, bottom = height - 30;
      const values = points.flatMap(p => [p.actual, p.predicted]);
      const maximum = Math.max(50, Math.ceil(Math.max(...values) / 50) * 50);
      const minimum = Math.min(0, Math.floor(Math.min(...values) / 50) * 50);
      const x = (timestamp: string) => left + (slot(timestamp) - slot(slice.start)) * (right - left) / Math.max(1, slice.expectedHours - 1);
      const y = (value: number) => bottom - (value - minimum) * (bottom - top) / (maximum - minimum);
      ctx.font = "11px system-ui"; ctx.fillStyle = "#4d6256"; ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const value = minimum + i * (maximum - minimum) / 4;
        ctx.strokeStyle = "#d8dfd4"; ctx.beginPath();
        ctx.moveTo(left, y(value)); ctx.lineTo(right, y(value)); ctx.stroke();
        ctx.fillText(value.toFixed(0), 3, y(value) + 4);
      }
      ctx.fillText("kW", 3, 10);
      ctx.fillText(slice.start.slice(5), left, height - 8);
      ctx.textAlign = "right";
      ctx.fillText(`${slice.endExclusive.slice(5)} excl.`, right, height - 8);
      for (const key of ["actual", "predicted"] as const) {
        ctx.strokeStyle = key === "actual" ? "#235b49" : "#9d492d";
        ctx.fillStyle = ctx.strokeStyle; ctx.lineWidth = 2;
        ctx.setLineDash(key === "actual" ? [] : [5, 3]); ctx.beginPath();
        points.forEach((p, i) => {
          if (i && slot(p.timestamp) - slot(points[i - 1].timestamp) === 1) ctx.lineTo(x(p.timestamp), y(p[key]));
          else ctx.moveTo(x(p.timestamp), y(p[key]));
        });
        ctx.stroke();
        // Dots keep isolated stored hours visible without bridging missing data.
        for (const p of points) { ctx.beginPath(); ctx.arc(x(p.timestamp), y(p[key]), 1.5, 0, Math.PI * 2); ctx.fill(); }
      }
      ctx.setLineDash([]); ctx.strokeStyle = "#41574a"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x(point.timestamp), top); ctx.lineTo(x(point.timestamp), bottom); ctx.stroke();
    };
    const observer = new ResizeObserver(render); observer.observe(canvas); render();
    return () => observer.disconnect();
  }, [slice, points, point]);
  if (!point) return null;
  return <>
    <div className="legend"><span>Observed · kW</span><span>Predicted · kW</span></div>
    <canvas ref={ref} role="img" aria-label="Observed and predicted demand on one kW scale. Blank intervals have no stored predictions. Use Inspect an hour for exact readings and errors." />
    <label className="slider">Inspect an hour
      <input type="range" min={0} max={points.length - 1} value={index}
        aria-valuetext={reading(point)} aria-describedby="hour-help"
        onChange={e => select(Number(e.target.value))} />
    </label>
    <p id="hour-help">Arrow keys move between saved hours. Home / End jump to the first / last saved hour.</p>
    <output className="point" aria-live="polite">{reading(point)}</output>
  </>;
}

export function ForecastExplorer({ path, selected, leader, models }: { path: string; selected: string; leader: string; models: string[] }) {
  const [model, setModel] = useState(selected);
  const [week, setWeek] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; slice: Slice }>();
  const [error, setError] = useState("");
  const [start, endExclusive] = weeks[week];
  const query = new URLSearchParams({ model, start, endExclusive }).toString();
  const key = `${path}?${query}`;
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    fetch(`/api/${key}`, { signal: controller.signal }).then(async response => {
      if (!response.ok) throw Error(`Forecast unavailable (HTTP ${response.status}).`);
      const slice: Slice = await response.json();
      if (!controller.signal.aborted) setLoaded({ key, slice });
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); });
    return () => controller.abort();
  }, [key]);
  const slice = loaded?.key === key ? loaded.slice : undefined;
  const coverage = slice?.coverage.find(c => c.model === model);
  return <section className="panel forecast" aria-labelledby="forecast-title" aria-busy={!slice && !error}>
    <div className="section-head"><div>
      <h2 id="forecast-title">March forecast explorer</h2>
      <p>Saved one-hour-ahead predictions · demand and errors in kW</p>
    </div><div className="filters">
      <label>Forecast model<select value={model} onChange={e => setModel(e.target.value)}>
        {models.map(name => <option key={name} value={name}>{name}{name === selected ? " · February pick" : ""}{name === leader ? " · March leader" : ""}</option>)}
      </select></label>
      <label>March week<select value={week} onChange={e => setWeek(Number(e.target.value))}>
        {weeks.map((w, i) => <option key={w[0]} value={i}>{w[2]}</option>)}
      </select></label>
    </div></div>
    <p>February pick: {selected}. Exploratory March leader: {leader}. Viewing a week does not change model selection.</p>
    {error ? <p className="error" role="alert">{error}</p> : !slice ? <p role="status">Loading saved forecast…</p> : <>
      <p className="coverage" role="status">{slice.evidence === "summary-preview" ? "Older summary preview only" : "Saved prediction export"} · {coverage?.rows ?? 0} stored March hours for this model.
        {coverage?.first && <> Coverage: {coverage.first} to {coverage.last}.</>}
        {" "}{slice.points.length} / {slice.expectedHours} hours in this slice.</p>
      <p>{slice.timestampConvention}. Weeks use an exclusive end boundary.</p>
      {slice.evidence === "summary-preview" && <p>Only the February-selected model’s first 48 March labels were retained in this older summary. Other models and later hours have no saved trace. No predictions are reconstructed.</p>}
      {slice.missingHours > 0 && <p>{slice.missingHours} hours in this slice have no stored prediction. {slice.evidence === "prediction-export" ? "Missing listed readings break the 24-hour history window; uncovered hours remain blank." : "The preview does not cover the entire week."} No interpolation or imputation.</p>}
      {slice.points.length ? <TraceChart key={key} slice={slice} /> : <p className="empty">No saved trace for this model and week. Choose another model or March 1–7 for an older preview.</p>}
    </>}
    <p>Signed residual = observed − predicted; positive means underprediction. Absolute error = |residual|. April–May remains held.</p>
  </section>;
}
