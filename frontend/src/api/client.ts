export type Segment = string | { items: true };
export type Node = {
  seen: number;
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

export type Variant = {
  id: number;
  project_id: number;
  method: string;
  route_template: string;
  status_code: number;
  media_type: string;
  baseline_version: number | null;
  status: string;
  observation_count: number;
  open_finding_count: number;
};
export type Baseline = {
  id: number;
  version: number;
  status: string;
  sample_count: number;
  schema_json: Node;
};
export type Detail = Variant & {
  active: Baseline | null;
  candidate: Baseline | null;
};
export type StoredFinding = Omit<Finding, "path"> & {
  id: number;
  variant_id: number;
  baseline_id: number;
  review_status: string;
  occurrences: number;
};
export type Dashboard = {
  endpoints_monitored: number;
  responses_analysed: number;
  endpoints_with_open_drift: number;
  open_high_severity_findings: number;
  candidates_awaiting_approval: number;
  last_observation_time: string | null;
};

export async function request<T>(
  path: string,
  options: RequestInit = {},
  origin = base,
): Promise<T> {
  const res = await fetch(origin + path, { cache: "no-store", ...options });
  if (!res.ok) {
    const problem = await res.json().catch(() => null);
    throw new Error(
      problem?.error?.message || "Request failed (HTTP " + res.status + ").",
    );
  }
  return res.json();
}
export function change<T>(
  path: string,
  method: string,
  body?: unknown,
  origin?: string,
) {
  return request<T>(
    path,
    {
      method,
      ...(body === undefined
        ? {}
        : {
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }),
    },
    origin,
  );
}
