export type Segment = string | { items: true };
export type Node = {
  types: Record<string, number>;
  properties?: Record<string, Node>;
  items?: Node | null;
};
export type Level = "high" | "medium" | "low" | "info";
export type Finding = {
  fingerprint: string;
  path: Segment[];
  path_display: string;
  category: string;
  severity: Level;
  explanation: string;
  suggestion: string;
  confidence: string;
};
export type Report = {
  status: string;
  counts: Record<Level, number>;
  findings: Finding[];
  before: { root: Node };
  after: { root: Node };
};
const base = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);
export async function compare(
  before: unknown,
  after: unknown,
): Promise<Report> {
  const response = await fetch(base + "/api/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ before, after }),
  });
  const data = await response.json();
  if (!response.ok)
    throw new Error(data.error?.message || "Comparison failed.");
  return data;
}
