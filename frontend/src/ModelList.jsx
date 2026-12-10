import { useState } from "react";
import modelGroups from "../../db/model_groups.json";

// The active models, from GET /models?active=true, sorted into groups by
// each model's `category` (db/models.json). The groups, their order and
// their blurbs come from db/model_groups.json; hidden groups (models for
// checking the system) are left off the list, though #/model/<id> still
// opens them. This is the site's only list of models.
// Each group is a <details> that starts closed; the groups a visitor opens
// stay open for the session, so coming back from a model finds the list as
// they left it.

const GROUPS = modelGroups.filter((g) => !g.hidden).map((g) => [g.name, g.blurb]);
const HIDDEN = new Set(modelGroups.filter((g) => g.hidden).map((g) => g.name));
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

const REPO = "https://github.com/gcallah/indras_net/blob/master";

// A model's links besides "Run it": those in the catalogue (documentation,
// a paper, a video), whose site paths are relative to the site's root, one
// folder up from the runner, and its source on GitHub.
function modelLinks(m) {
  const fromSite = (href) => (/^[a-z]+:/i.test(href) ? href : `../${href}`);
  return [
    ...(m.links || []).map((l) => ({ text: l.text, href: fromSite(l.href) })),
    { text: "Source", href: `${REPO}/${m.package}/${m.module}.py` },
  ];
}

// A card is not one big link, so its text can be selected; a click on it
// (but not the end of a drag that selected text) still opens the model.
function openCard(e, id) {
  if (e.target.closest("a")) return;
  if (window.getSelection().toString()) return;
  window.location.hash = `#/model/${id}`;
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
                <article className="card" onClick={(e) => openCard(e, m.modelID)}>
                  <h2>
                    <a href={`#/model/${m.modelID}`}>{m.name}</a>
                  </h2>
                  <p>{m.doc}</p>
                  {m.shows && <p className="shows"><strong>It shows:</strong> {m.shows}</p>}
                  <p className="links">
                    <a className="go" href={`#/model/${m.modelID}`}>Run it →</a>
                    {modelLinks(m).map((l) => (
                      <a key={l.href} href={l.href}>{l.text}</a>
                    ))}
                  </p>
                </article>
              </li>
            ))}
          </ul>
        </details>
      ))}
    </>
  );
}
