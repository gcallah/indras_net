// The model's groups and their colours, from model.env.members.
//
// Models name their colours in Python (lib/display_methods.py: "red",
// "blue", "tan" ...). We draw on a dark surface, so each name maps to a
// step chosen for it: the categorical hues are the validated dark steps of
// the dataviz reference palette; green leans teal and tomato amber so they
// stay apart from red for colour-blind readers. Black and white swap, as
// in any dark theme: "black" (usually the thing of interest, e.g. a live
// cell) becomes a light ink, "white" a dim slate.
const NAMED = {
  blue: "#338ced",
  red: "#eb6263",
  green: "#14b39a",
  orange: "#e76624",
  yellow: "#e8c547",
  purple: "#9887ef",
  magenta: "#e24d8b",
  cyan: "#19a7b5",
  navy: "#5468e8",
  tan: "#c9a46b",
  tomato: "#f5a524",
  darkred: "#b8404c",
  springgreen: "#5ad69c",
  limegreen: "#8bd346",
  gray: "#8b92b5",
  grey: "#8b92b5",
  black: "#e8eaf6",
  white: "#5b6494",
};

// For groups with no colour, in a fixed order (never cycled by rank).
const SPARE = ["#338ced", "#e76624", "#14b39a", "#e8c547", "#e24d8b",
  "#9887ef", "#eb6263", "#8bd346"];

export function toColor(name, i = 0) {
  if (!name) return SPARE[i % SPARE.length];
  return NAMED[String(name).toLowerCase()] || name;
}

export function groupsOf(env) {
  return Object.entries(env.members || {}).map(([name, g], i) => ({
    name,
    color: toColor(g.color, i),
    agents: Object.entries(g.members || {})
      .filter(([, a]) => a && typeof a === "object")
      .map(([key, a]) => ({ key, pos: a.pos })),
  }));
}

export function colorFor(name, groups, i) {
  const g = groups.find((x) => x.name === name);
  return g ? g.color : toColor(null, i);
}
