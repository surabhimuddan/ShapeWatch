import { useState } from "react";
import {
  change,
  request,
  type Baseline,
  type Detail,
  type Node,
  type StoredFinding,
  type Variant,
} from "../api/client";
import { Pending, useAction, useLive } from "../components/live";
import { FindingRows, variantName } from "./Findings";

function Schema({
  node,
  name = "(root)",
  presence,
}: {
  node: Node;
  name?: string;
  presence?: number;
}) {
  return (
    <li>
      <code>{name}</code>{" "}
      <small>
        {Object.keys(node.types).join(" | ")}{" "}
        {presence !== undefined &&
          " · " + Number((100 * presence).toFixed(1)) + "% present"}
      </small>
      <ul>
        {Object.entries(node.properties || {}).map(([key, child]) => (
          <Schema
            key={key}
            node={child}
            name={JSON.stringify(key)}
            presence={child.seen / node.types.object}
          />
        ))}
        {node.items && <Schema node={node.items} name="[]" />}
      </ul>
    </li>
  );
}
export function BaselineView({ row }: { row: Baseline }) {
  return (
    <article>
      <h3>
        {row.status} v{row.version} · {row.sample_count} samples
      </h3>
      <ul className="tree">
        <Schema node={row.schema_json} />
      </ul>
    </article>
  );
}
function Endpoint({ id, back }: { id: number; back: () => void }) {
  const [rev, setRevision] = useState(0),
    action = useAction(),
    path = "/api/variants/" + id;
  const detail = useLive<Detail>(path, rev),
    history = useLive<Baseline[]>(path + "/baselines", rev),
    findings = useLive<StoredFinding[]>("/api/findings?variant_id=" + id, rev);
  async function download() {
    const report = await request(path + "/report?format=json");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "drift-variant-" + id + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const d = detail.data;
  return (
    <>
      <button onClick={back}>← All endpoints</button>
      {!d ? (
        <Pending error={detail.error} />
      ) : (
        <>
          <h2>{variantName(d)}</h2>
          <button onClick={() => action.run(download)} disabled={action.busy}>
            Export JSON
          </button>
          <h2>Baselines</h2>
          <div className="pair">
            {d.active ? (
              <BaselineView row={d.active} />
            ) : (
              <p>No approved baseline.</p>
            )}
            {d.candidate ? (
              <div>
                <BaselineView row={d.candidate} />
                <button
                  className="primary"
                  disabled={action.busy || !d.candidate.sample_count}
                  onClick={() =>
                    action.run(async () => {
                      await change(
                        "/api/baselines/" + d.candidate!.id + "/approve",
                        "POST",
                      );
                      setRevision((n) => n + 1);
                    })
                  }
                >
                  Approve candidate
                </button>
              </div>
            ) : (
              <p>No pending candidate.</p>
            )}
          </div>
          {action.error && <p role="alert">{action.error}</p>}
          <h2>Version history</h2>
          {history.data ? (
            history.data.length ? (
              <ul>
                {history.data.map((b) => (
                  <li key={b.id}>
                    v{b.version} · {b.status} · {b.sample_count} samples
                  </li>
                ))}
              </ul>
            ) : (
              <p>No versions yet.</p>
            )
          ) : (
            <Pending error={history.error} />
          )}
          <h2>Findings</h2>
          {findings.data ? (
            <FindingRows rows={findings.data} />
          ) : (
            <Pending error={findings.error} />
          )}
        </>
      )}
    </>
  );
}
export function Endpoints() {
  const [id, select] = useState<number | null>(null),
    list = useLive<Variant[]>("/api/variants");
  if (id !== null) return <Endpoint id={id} back={() => select(null)} />;
  if (!list.data) return <Pending error={list.error} />;
  if (!list.data.length)
    return (
      <p>No observations yet. Send a request through Drift in Playground.</p>
    );
  return (
    <div className="overflow-x-auto">
      <table>
        <thead>
          <tr>
            {[
              "Method",
              "Route",
              "HTTP status",
              "Baseline",
              "Samples",
              "Open findings",
            ].map((s) => (
              <th key={s}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {list.data.map((v) => (
            <tr key={v.id}>
              <td>{v.method}</td>
              <td>
                <button onClick={() => select(v.id)}>{v.route_template}</button>
                <small>
                  #{v.id} · {v.media_type}
                </small>
              </td>
              <td>{v.status_code}</td>
              <td>
                {v.status} {v.baseline_version && "v" + v.baseline_version}
              </td>
              <td>{v.observation_count}</td>
              <td>{v.open_finding_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
