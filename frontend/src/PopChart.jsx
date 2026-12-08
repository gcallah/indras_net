import { groupsOf, colorFor } from "./groups.js";

// One line per group (or per good, in the money model) from env.pop_hist.
const W = 720, H = 280, L = 48, R = 12, T = 12, B = 32;

export default function PopChart({ env }) {
  const hist = env.pop_hist || { pops: {} };
  const series = Object.entries(hist.pops || {});
  const groups = groupsOf(env);
  const n = Math.max(1, ...series.map(([, v]) => v.length));
  const max = Math.max(1, ...series.flatMap(([, v]) => v));
  const x = (i) => L + (n === 1 ? 0 : (i / (n - 1)) * (W - L - R));
  const y = (v) => T + (1 - v / max) * (H - T - B);
  const ticks = niceTicks(max);
  const xticks = niceTicks(n - 1).filter((t) => t <= n - 1);

  if (!series.length) return <p className="muted">No population history yet.</p>;

  return (
    <>
      <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label="Population of each group over time">
        <rect x="0" y="0" width={W} height={H} fill="#f6f1e3" rx="6" />
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} stroke="rgba(13,18,48,.1)" />
            <text x={L - 8} y={y(t) + 4} textAnchor="end">{t}</text>
          </g>
        ))}
        {xticks.map((t) => (
          <text key={t} x={x(t)} y={H - 10} textAnchor="middle">{t}</text>
        ))}
        {series.map(([name, v], i) => {
          const d = v.map((p, j) => `${j ? "L" : "M"}${x(j).toFixed(1)},${y(p).toFixed(1)}`).join("");
          const c = colorFor(name, groups, i);
          return (
            <g key={name}>
              <path d={d} fill="none" stroke="rgba(13,18,48,.35)" strokeWidth="4.5" strokeLinejoin="round" />
              <path d={d} fill="none" stroke={c} strokeWidth="2.5" strokeLinejoin="round">
                <title>{`${name}: ${fmt(v[v.length - 1])}`}</title>
              </path>
            </g>
          );
        })}
      </svg>
      <ul className="legend">
        {series.map(([name, v], i) => (
          <li key={name}>
            <span className="swatch" style={{ background: colorFor(name, groups, i) }} />
            {name} <span className="muted">{fmt(v[v.length - 1])}</span>
          </li>
        ))}
      </ul>
    </>
  );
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
