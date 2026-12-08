import { useEffect, useRef } from "react";
import { groupsOf } from "./groups.js";

// Agents at their grid positions, coloured by group. y = 0 is at the bottom.
export default function Grid({ env }) {
  const canvas = useRef(null);
  const w = Number(env.width) || 1;
  const h = Number(env.height) || 1;
  const groups = groupsOf(env);

  useEffect(() => {
    const c = canvas.current;
    const box = Math.min(c.parentElement.clientWidth, 600);
    const cell = Math.max(2, Math.floor(box / Math.max(w, h)));
    const dpr = window.devicePixelRatio || 1;
    c.width = w * cell * dpr;
    c.height = h * cell * dpr;
    c.style.width = `${w * cell}px`;
    c.style.height = `${h * cell}px`;
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = "#f6f1e3";
    g.fillRect(0, 0, w * cell, h * cell);
    if (cell >= 8) {
      g.strokeStyle = "rgba(13, 18, 48, .07)";
      g.beginPath();
      for (let x = 0; x <= w; x++) g.moveTo(x * cell + 0.5, 0), g.lineTo(x * cell + 0.5, h * cell);
      for (let y = 0; y <= h; y++) g.moveTo(0, y * cell + 0.5), g.lineTo(w * cell, y * cell + 0.5);
      g.stroke();
    }
    const r = Math.max(1, cell * 0.4);
    g.lineWidth = cell >= 6 ? 1 : 0;
    g.strokeStyle = "rgba(13, 18, 48, .45)";
    for (const grp of groups) {
      g.fillStyle = grp.color;
      for (const a of grp.agents) {
        if (!Array.isArray(a.pos)) continue;
        const [x, y] = a.pos;
        const cx = (x + 0.5) * cell;
        const cy = (h - y - 0.5) * cell;
        g.beginPath();
        g.arc(cx, cy, r, 0, Math.PI * 2);
        g.fill();
        if (g.lineWidth) g.stroke();
      }
    }
  });

  return (
    <>
      <div className="grid-box">
        <canvas ref={canvas} role="img" aria-label={`Grid of ${w} by ${h} with the agents`} />
      </div>
    </>
  );
}
