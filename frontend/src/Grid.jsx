import { useEffect, useRef, useState } from "react";
import { groupsOf } from "./groups.js";

// Agents at their grid positions, coloured by group. y = 0 is at the bottom.
//
// Packed grids (cellular automata, where most cells hold an agent) draw
// each agent as a rounded tile; sparse ones as a dot with a soft glow.
// Between periods, agents glide from their old cell to the new one and
// newcomers fade in. Hovering over a cell names its group.
const SURFACE = "#121838";
const SURFACE_EDGE = "#0c1130";
const LATTICE = "rgba(232, 234, 246, .07)";
const TWEEN_MS = 140;
const MAX_GLIDE = 2;        // longer jumps (e.g. wrapping round) don't glide
const PACKED = 0.35;        // share of cells filled above which we tile
const MAX_GLOWS = 1500;     // glow costs time: skip it for big crowds

export default function Grid({ env }) {
  const canvas = useRef(null);
  const prev = useRef(new Map());      // agent key -> [x, y] last drawn
  const frame = useRef(0);
  const [hover, setHover] = useState(null);
  const w = Number(env.width) || 1;
  const h = Number(env.height) || 1;
  const groups = groupsOf(env);
  const cellOf = useRef(new Map());    // "x,y" -> group name, for hover

  useEffect(() => {
    const c = canvas.current;
    const box = Math.min(c.closest(".grid-box").clientWidth, 640);
    const cell = Math.max(2, Math.floor(box / Math.max(w, h)));
    const dpr = window.devicePixelRatio || 1;
    c.width = w * cell * dpr;
    c.height = h * cell * dpr;
    c.style.width = `${w * cell}px`;
    c.style.height = `${h * cell}px`;
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);

    const agents = [];
    const cells = new Map();
    for (const grp of groups) {
      for (const a of grp.agents) {
        if (!Array.isArray(a.pos)) continue;
        const [x, y] = a.pos;
        agents.push({ key: a.key, x, y, color: grp.color, from: prev.current.get(a.key) });
        cells.set(`${x},${y}`, grp.name);
      }
    }
    cellOf.current = cells;
    const packed = agents.length / (w * h) > PACKED;
    const glow = !packed && cell >= 5 && agents.length <= MAX_GLOWS;

    const draw = (t) => {
      paintSurface(g, w, h, cell);
      const ease = 1 - (1 - t) ** 3;
      for (const a of agents) {
        let { x, y } = a;
        let alpha = 1;
        if (!a.from) {
          alpha = ease;
        } else if (Math.abs(a.from[0] - x) <= MAX_GLIDE && Math.abs(a.from[1] - y) <= MAX_GLIDE) {
          x = a.from[0] + (x - a.from[0]) * ease;
          y = a.from[1] + (y - a.from[1]) * ease;
        }
        const cx = (x + 0.5) * cell;
        const cy = (h - y - 0.5) * cell;
        g.globalAlpha = alpha;
        g.fillStyle = a.color;
        if (packed) {
          const s = cell * 0.86;
          roundRect(g, cx - s / 2, cy - s / 2, s, s, Math.max(1, cell * 0.22));
        } else {
          if (glow) {
            g.shadowColor = a.color;
            g.shadowBlur = cell * 0.9;
          }
          g.beginPath();
          g.arc(cx, cy, Math.max(1, cell * 0.36), 0, Math.PI * 2);
          g.fill();
          g.shadowBlur = 0;
        }
      }
      g.globalAlpha = 1;
    };

    cancelAnimationFrame(frame.current);
    const moving = agents.some((a) => !a.from || a.from[0] !== a.x || a.from[1] !== a.y);
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (!moving || reduce || prev.current.size === 0) {
      draw(1);
    } else {
      const start = performance.now();
      const step = (now) => {
        const t = Math.min(1, (now - start) / TWEEN_MS);
        draw(t);
        if (t < 1) frame.current = requestAnimationFrame(step);
      };
      frame.current = requestAnimationFrame(step);
    }
    prev.current = new Map(agents.map((a) => [a.key, [a.x, a.y]]));
    return () => cancelAnimationFrame(frame.current);
  });

  const onMove = (e) => {
    const r = canvas.current.getBoundingClientRect();
    // the canvas may be scaled down to fit, so measure the drawn size:
    const x = Math.floor(((e.clientX - r.left) / r.width) * w);
    const y = h - 1 - Math.floor(((e.clientY - r.top) / r.height) * h);
    const name = cellOf.current.get(`${x},${y}`);
    setHover({ x, y, name, left: e.clientX - r.left, top: e.clientY - r.top });
  };

  return (
    <div className="grid-box">
      <div className="grid-frame">
        <canvas ref={canvas} role="img" aria-label={`Grid of ${w} by ${h} with the agents`}
          onMouseMove={onMove} onMouseLeave={() => setHover(null)} />
        {hover && hover.x >= 0 && hover.x < w && hover.y >= 0 && hover.y < h && (
          <div className="tip" style={{ left: hover.left, top: hover.top }}>
            <strong>{hover.name || "Empty"}</strong>
            <span className="muted"> ({hover.x}, {hover.y})</span>
          </div>
        )}
      </div>
    </div>
  );
}

// A dark field, a touch lighter in the middle, with a faint lattice at the
// cell corners when cells are big enough to show it.
function paintSurface(g, w, h, cell) {
  const W = w * cell, H = h * cell;
  const grad = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, Math.max(W, H) * 0.75);
  grad.addColorStop(0, SURFACE);
  grad.addColorStop(1, SURFACE_EDGE);
  g.fillStyle = grad;
  g.fillRect(0, 0, W, H);
  if (cell >= 10) {
    g.fillStyle = LATTICE;
    for (let x = 1; x < w; x++) {
      for (let y = 1; y < h; y++) g.fillRect(x * cell - 0.5, y * cell - 0.5, 1, 1);
    }
  }
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
  g.fill();
}
