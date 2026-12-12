import { STATES } from "../format.js";

export function Badge({ tone = "neutral", children }) {
  return <span className={`badge badge--${tone}`}>{children}</span>;
}

// Colour and text together, so the state is never told by colour alone.
export function StateBadge({ state }) {
  const known = STATES[state] ?? { label: state.replace("_", " "), tone: "neutral" };
  return <Badge tone={known.tone}>{known.label}</Badge>;
}
