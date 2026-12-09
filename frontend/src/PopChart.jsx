import { useId, useState } from "react";
import { groupsOf, colorFor } from "./groups.js";

// One line per group (or per good, in the money model) from env.pop_hist.
// Thin lines over a faint area fill; up to four series are also labelled at
// their ends; hovering shows a crosshair and every series' value then.
const W = 760, H = 300, L = 48, T = 14, B = 32;
const LABELS_UP_TO = 4;
const LABEL_GAP = 15;       // vertical room each end label needs

export default function PopChart({ env }) {
  const uid = useId().replace(/:/g, "");
  const [at, setAt] = useState(null);       // hovered period
  const hist = env.pop_hist || { pops: {} };
  const series = Object.entries(hist.pops || {});
  const groups = groupsOf(env);
  const labelled = series.length > 1 && series.length <= LABELS_UP_TO;
  const R = labelled ? 120 : 14;
  const n = Math.max(1, ...series.map(([, v]) => v.length));
  const max = Math.max(1, ...series.flatMap(([, v]) => v));
  const x = (i) => L + (n === 1 ? 0 : (i / (n - 1)) * (W - L - R));
  const y = (v) => T + (1 - v / max) * (H - T - B);
  const ticks = niceTicks(max);
  const xticks = niceTicks(n - 1).filter((t) => t <= n - 1);

  if (!series.length) return <p className="muted">No population history yet.</p>;

  const lines = series.map(([name, v], i) => ({
    name, v, color: colorFor(name, groups, i),
    d: v.map((p, j) => `${j ? "L" : "M"}${x(j).toFixed(1)},${y(p).toFixed(1)}`).join(""),
  }));
  const ends = labelled ? spreadLabels(lines.map((s) => ({
    name: s.name, color: s.color, value: s.v[s.v.length - 1],
    y: y(s.v[s.v.length - 1]), x: x(s.v.length - 1),
  }))) : [];

  const onMove = (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * W;
    const i = Math.round(((px - L) / (W - L - R)) * (n - 1));
    setAt(Math.max(0, Math.min(n - 1, i)));
  };
  const tipLeft = at !== null && x(at) > (W - R) * 0.6;

  return (
    <>
      <div className="chart-wrap">
        <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img"
          aria-label="Population of each group over time"
          onMouseMove={onMove} onMouseLeave={() => setAt(null)}>
          <defs>
            {lines.map((s, i) => (
              <linearGradient key={s.name} id={`${uid}-fill-${i}`} x1="0" x2="0" y1="0" y2="1">
                <stop offset="0" stopColor={s.color} stopOpacity=".13" />
                <stop offset="1" stopColor={s.color} stopOpacity="0" />
              </linearGradient>
            ))}
          </defs>
          <rect x="0" y="0" width={W} height={H} rx="10" className="chart-surface" />
          {ticks.map((t) => (
            <g key={t}>
              <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="gridline" />
              <text x={L - 10} y={y(t) + 4} textAnchor="end" className="tick">{fmt(t)}</text>
            </g>
          ))}
          <line x1={L} x2={W - R} y1={y(0)} y2={y(0)} className="baseline" />
          {xticks.map((t) => (
            <text key={t} x={x(t)} y={H - 10} textAnchor="middle" className="tick">{t}</text>
          ))}
          {series.length <= LABELS_UP_TO && lines.map((s, i) => (
            <path key={`a${s.name}`} d={`${s.d}L${x(s.v.length - 1)},${y(0)}L${x(0)},${y(0)}Z`}
              fill={`url(#${uid}-fill-${i})`} />
          ))}
          {lines.map((s) => (
            <path key={s.name} d={s.d} fill="none" stroke={s.color} strokeWidth="2"
              strokeLinejoin="round" strokeLinecap="round" />
          ))}
          {ends.map((e) => (
            <g key={e.name}>
              <circle cx={e.x} cy={e.dotY} r="4" fill={e.color} className="ring" />
              <text x={e.x + 10} y={e.y + 4} className="end-label">
                {e.name} <tspan className="end-value">{fmt(e.value)}</tspan>
              </text>
            </g>
          ))}
          {at !== null && (
            <g>
              <line x1={x(at)} x2={x(at)} y1={T} y2={y(0)} className="crosshair" />
              {lines.map((s) => at < s.v.length && (
                <circle key={s.name} cx={x(at)} cy={y(s.v[at])} r="4.5" fill={s.color} className="ring" />
              ))}
            </g>
          )}
        </svg>
        {at !== null && (
          <div className="chart-tip" style={{
            left: `${(x(at) / W) * 100}%`,
            transform: tipLeft ? "translateX(calc(-100% - 12px))" : "translateX(12px)",
          }}>
            <div className="tip-head">Period {at}</div>
            {lines.map((s) => at < s.v.length && (
              <div key={s.name} className="tip-row">
                <span className="swatch" style={{ background: s.color }} />
                <span>{s.name}</span>
                <strong>{fmt(s.v[at])}</strong>
              </div>
            ))}
          </div>
        )}
      </div>
      <ul className="legend">
        {lines.map((s) => (
          <li key={s.name}>
            <span className="swatch" style={{ background: s.color }} />
            {s.name} <span className="muted">{fmt(s.v[s.v.length - 1])}</span>
          </li>
        ))}
      </ul>
    </>
  );
}

// Push end labels apart so they don't overlap, keeping their order;
// each label's dot stays on its line.
function spreadLabels(items) {
  const sorted = items.map((it) => ({ ...it, dotY: it.y })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i].y - sorted[i - 1].y < LABEL_GAP) sorted[i].y = sorted[i - 1].y + LABEL_GAP;
  }
  const overflow = sorted.length ? sorted[sorted.length - 1].y - (H - B) : 0;
  if (overflow > 0) sorted.forEach((s) => { s.y -= overflow; });
  return sorted;
}

// Whole numbers as they are; others to at most two decimal places.
function fmt(v) {
  return Number.isInteger(v) ? String(v) : String(Math.round(v * 100) / 100);
}

function niceTicks(max) {
  if (max <= 0) return [0];
  const raw = max / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((s) => s * mag).find((s) => s >= raw);
  const out = [];
  for (let t = 0; t <= max + 1e-9; t += step) out.push(Math.round(t * 1e6) / 1e6);
  return out;
}
