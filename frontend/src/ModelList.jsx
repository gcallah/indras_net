import { useState } from "react";

// The active models, from GET /models?active=true, sorted into groups by
// each model's `category` (db/models.json). Each group is a <details> that
// starts closed; the groups a visitor opens stay open for the session, so
// coming back from a model finds the list as they left it.

const GROUPS = [
  ["Society and politics",
    "How people sort themselves, spread news and panic, vote, cooperate and get stuck in traffic."],
  ["Economics",
    "Markets, money, trade, shops and recessions, built up from individual buyers and sellers."],
  ["Life and ecology",
    "Predators and prey, epidemics, flocks, fireflies, fires and insects at work."],
  ["Patterns and physics",
    "Cellular automata, magnets, sandpiles and crystals: complex patterns from simple rules."],
];
// Models for checking the system, not for visitors: left off the list,
// though #/model/<id> still opens them.
const HIDDEN = new Set(["Testing"]);
const OTHER = "Other models";
const KEY = "indra-open-groups";

function loadOpen() {
  try {
    return new Set(JSON.parse(sessionStorage.getItem(KEY)) || []);
  } catch {
    return new Set();
  }
}

function grouped(models) {
  const known = new Map(GROUPS.map(([name, blurb]) => [name, { name, blurb, models: [] }]));
  const other = { name: OTHER, blurb: "", models: [] };
  for (const m of models) {
    if (HIDDEN.has(m.category)) continue;
    (known.get(m.category) || other).models.push(m);
  }
  return [...known.values(), other].filter((g) => g.models.length > 0);
}

export default function ModelList({ models }) {
  const [open, setOpen] = useState(loadOpen);

  function toggle(name, isOpen) {
    setOpen((prev) => {
      if (prev.has(name) === isOpen) return prev;
      const next = new Set(prev);
      if (isOpen) next.add(name);
      else next.delete(name);
      sessionStorage.setItem(KEY, JSON.stringify([...next]));
      return next;
    });
  }

  return (
    <>
      <h1>Run a model</h1>
      <p className="lede">
        Pick a model, set its parameters, and watch it run. Each model runs in its
        own process on the Indra API server. Open a group to see its models.
      </p>
      {grouped(models).map((g) => (
        <details
          key={g.name}
          className="model-group"
          open={open.has(g.name)}
          onToggle={(e) => toggle(g.name, e.currentTarget.open)}
        >
          <summary>
            <span className="group-name">{g.name}</span>
            <span className="group-count">
              {g.models.length} {g.models.length === 1 ? "model" : "models"}
            </span>
            {g.blurb && <span className="group-blurb">{g.blurb}</span>}
          </summary>
          <ul className="cards">
            {g.models.map((m) => (
              <li key={m.modelID}>
                <a className="card" href={`#/model/${m.modelID}`}>
                  <h2>{m.name}</h2>
                  <p>{m.doc}</p>
                  {m.shows && <p className="shows"><strong>It shows:</strong> {m.shows}</p>}
                  <span className="go">Run it →</span>
                </a>
              </li>
            ))}
          </ul>
        </details>
      ))}
    </>
  );
}
