// The model's groups and their colours, from model.env.members.
const SPARE = ["#3b6fd8", "#d8453b", "#2f9e5a", "#b8860b", "#8a4fc7", "#d2691e", "#0f8b8d", "#c2185b"];

export function groupsOf(env) {
  return Object.entries(env.members || {}).map(([name, g], i) => ({
    name,
    color: g.color || SPARE[i % SPARE.length],
    agents: Object.values(g.members || {}).filter((a) => a && typeof a === "object"),
  }));
}

export function colorFor(name, groups, i) {
  const g = groups.find((x) => x.name === name);
  return g ? g.color : SPARE[i % SPARE.length];
}
