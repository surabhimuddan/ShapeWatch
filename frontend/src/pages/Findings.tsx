import { useState } from "react";
import { CircleAlert, TriangleAlert, CirclePlus, Info } from "lucide-react";
import { change, type StoredFinding, type Variant } from "../api/client";
import { Pending, useAction, useLive } from "../components/live";
export const icons = {
  high: CircleAlert,
  medium: TriangleAlert,
  low: CirclePlus,
  info: Info,
};
export const variantName = (v: Variant) =>
  v.method +
  " " +
  v.route_template +
  " · " +
  v.status_code +
  " · " +
  v.media_type +
  " (#" +
  v.id +
  ")";

export function FindingRows({
  rows,
  refresh,
}: {
  rows: StoredFinding[];
  refresh?: () => void;
}) {
  const action = useAction();
  async function review(id: number, status: string) {
    await change("/api/findings/" + id, "PATCH", { review_status: status });
    refresh?.();
  }
  if (!rows.length) return <p>No matching findings.</p>;
  return (
    <>
      {action.error && <p role="alert">{action.error}</p>}
      <div className="overflow-x-auto">
        <table>
          <thead>
            <tr>
              {["Severity", "Finding", "Endpoint", "Occurrences", "Review"].map(
                (s) => (
                  <th key={s}>{s}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {rows.map((f) => {
              const Icon = icons[f.severity];
              return (
                <tr key={f.id}>
                  <td className={f.severity}>
                    <Icon size={16} /> {f.severity}
                  </td>
                  <td>
                    <code>{f.path_display}</code>
                    <small>
                      {f.category.replaceAll("_", " ")} · {f.explanation}
                    </small>
                    <small>{f.suggestion}</small>
                  </td>
                  <td>#{f.variant_id}</td>
                  <td>{f.occurrences}</td>
                  <td>
                    {f.review_status}
                    {refresh && (
                      <div className="review">
                        {f.review_status === "open" && (
                          <button
                            disabled={action.busy}
                            onClick={() =>
                              action.run(() => review(f.id, "acknowledged"))
                            }
                          >
                            Acknowledge
                          </button>
                        )}
                        {f.review_status !== "resolved" && (
                          <button
                            disabled={action.busy}
                            onClick={() =>
                              action.run(() => review(f.id, "resolved"))
                            }
                          >
                            Resolve
                          </button>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}
export function Findings() {
  const [severity, setSeverity] = useState(""),
    [status, setStatus] = useState(""),
    [variant, setVariant] = useState(""),
    [rev, setRevision] = useState(0);
  const options = useLive<Variant[]>("/api/variants");
  const query = new URLSearchParams();
  for (const [key, v] of [
    ["severity", severity],
    ["status", status],
    ["variant_id", variant],
  ])
    if (v) query.set(key, v);
  const list = useLive<StoredFinding[]>("/api/findings?" + query, rev);
  return (
    <>
      <div className="filters">
        <label>
          Severity
          <select
            aria-label="Severity"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="">All severities</option>
            {Object.keys(icons).map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Status
          <select
            aria-label="Status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {["open", "acknowledged", "resolved"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Endpoint
          <select
            aria-label="Endpoint"
            value={variant}
            onChange={(e) => setVariant(e.target.value)}
          >
            <option value="">All endpoints</option>
            {options.data?.map((v) => (
              <option key={v.id} value={v.id}>
                {variantName(v)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {options.error && <Pending error={options.error} />}
      {list.data ? (
        <FindingRows
          rows={list.data}
          refresh={() => setRevision((n) => n + 1)}
        />
      ) : (
        <Pending error={list.error} />
      )}
    </>
  );
}
