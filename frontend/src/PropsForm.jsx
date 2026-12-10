import { useState } from "react";

// The parameters that have a question are shown; the rest go back unchanged.
export default function PropsForm({ props, disabled, onSubmit }) {
  const [vals, setVals] = useState(() =>
    Object.fromEntries(Object.entries(props).map(([k, p]) => [k, p.val]))
  );
  const shown = Object.entries(props).filter(([, p]) => p.question);

  const submit = (e) => {
    e.preventDefault();
    const out = {};
    for (const [k, p] of Object.entries(props)) {
      let v = vals[k];
      if (p.atype === "INT") v = parseInt(v, 10);
      else if (p.atype === "DBL") v = parseFloat(v);
      if (typeof v === "number" && Number.isNaN(v)) v = p.val;
      out[k] = { ...p, val: v };
    }
    onSubmit(out);
  };

  return (
    <form className="props" onSubmit={submit}>
      {shown.map(([k, p]) => (
        <label key={k} className={p.atype === "BOOL" ? "check" : ""}>
          <span>{p.question}</span>
          {p.atype === "BOOL" ? (
            <input
              type="checkbox"
              checked={!!vals[k]}
              disabled={disabled}
              onChange={(e) => setVals({ ...vals, [k]: e.target.checked })}
            />
          ) : (
            <input
              type={p.atype === "INT" || p.atype === "DBL" ? "number" : "text"}
              step={p.atype === "DBL" ? "any" : "1"}
              min={p.lowval ?? undefined}
              max={p.hival ?? undefined}
              value={vals[k] ?? ""}
              disabled={disabled}
              onChange={(e) => setVals({ ...vals, [k]: e.target.value })}
            />
          )}
          {p.lowval != null && p.hival != null && (
            <small>
              {p.lowval} to {p.hival}
            </small>
          )}
        </label>
      ))}
      <button className="primary" type="submit" disabled={disabled}>
        Use these parameters
      </button>
    </form>
  );
}
