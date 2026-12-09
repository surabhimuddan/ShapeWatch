import { Stats } from "./components/live";
import { Findings, icons } from "./pages/Findings";
import { Endpoints } from "./pages/Endpoints";
import { Playground } from "./pages/Playground";
import { useState } from "react";
import {
  Activity,
  GitCompareArrows,
  Network,
  Flag,
  FlaskConical,
  ArrowRight,
  Braces,
} from "lucide-react";
import { compare, type Node, type Report, type Segment } from "./api/client";
import user1 from "../../examples/users/user-1.json";
import user2 from "../../examples/users/user-2.json";
import user3 from "../../examples/users/user-3.json";
import changedUser from "../../examples/changed-user.json";
import order from "../../examples/order.json";
import changedOrder from "../../examples/changed-order.json";

const examples = {
  Users: [[user1, user2, user3], changedUser],
  Orders: [order, changedOrder],
};
const pages = {
  Compare: GitCompareArrows,
  Endpoints: Network,
  Findings: Flag,
  Playground: FlaskConical,
};
function Tree({
  node,
  path = [],
  label = "(root)",
  changed,
}: {
  node: Node;
  path?: Segment[];
  label?: string;
  changed: Set<string>;
}) {
  return (
    <li>
      <span className={changed.has(JSON.stringify(path)) ? "changed" : ""}>
        {label} <small>{Object.keys(node.types).join(" | ")}</small>
      </span>
      <ul>
        {Object.entries(node.properties || {}).map(([key, child]) => (
          <Tree
            key={key}
            node={child}
            label={JSON.stringify(key)}
            path={[...path, key]}
            changed={changed}
          />
        ))}
        {node.items && (
          <Tree
            node={node.items}
            label="[]"
            path={[...path, { items: true }]}
            changed={changed}
          />
        )}
      </ul>
    </li>
  );
}

function Results({ result }: { result: Report }) {
  const changed = new Set(result.findings.map((f) => JSON.stringify(f.path)));
  return (
    <section className="results">
      <h2>
        {result.status === "no_drift"
          ? "No structural drift"
          : result.findings.length +
            (result.findings.length === 1 ? " finding" : " findings")}
      </h2>
      {result.findings.length > 0 && (
        <div className="overflow-x-auto">
          <table>
            <thead>
              <tr>
                <th>Severity</th>
                <th>Path / change</th>
                <th>Evidence and next step</th>
              </tr>
            </thead>
            <tbody>
              {result.findings.map((f) => {
                const Icon = icons[f.severity];
                return (
                  <tr key={f.fingerprint}>
                    <td className={f.severity}>
                      <Icon size={16} /> {f.severity}
                    </td>
                    <td>
                      <code>{f.path_display}</code>
                      <small>{f.category.replaceAll("_", " ")}</small>
                    </td>
                    <td>
                      {f.explanation}
                      <small>{f.suggestion}</small>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <div className="pair">
        {(["before", "after"] as const).map((side) => (
          <article key={side}>
            <h3>{side} tree</h3>
            <ul className="tree">
              <Tree node={result[side].root} changed={changed} />
            </ul>
          </article>
        ))}
      </div>
    </section>
  );
}

export default function App() {
  const [page, setPage] = useState("Compare"),
    [before, setBefore] = useState(""),
    [after, setAfter] = useState("");
  const [result, setResult] = useState<Report | null>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  function reset() {
    setResult(null);
    setError("");
  }
  async function submit() {
    reset();
    setBusy(true);
    try {
      setResult(await compare(JSON.parse(before), JSON.parse(after)));
    } catch (e) {
      setError(
        e instanceof SyntaxError
          ? "Enter valid JSON in both editors."
          : e instanceof Error
            ? e.message
            : "Comparison failed.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <Activity /> Drift
        </div>
        <nav>
          {Object.entries(pages).map(([name, Icon]) => (
            <button
              aria-current={name === page ? "page" : undefined}
              key={name}
              onClick={() => setPage(name)}
            >
              <Icon size={18} />
              {name}
            </button>
          ))}
        </nav>
      </aside>
      <main>
        <header>
          <GitCompareArrows size={18} /> Workspace / {page}
        </header>
        <Stats />
        <h1>{page}</h1>
        <div hidden={page !== "Playground"}>
          <Playground />
        </div>
        {page !== "Compare" ? (
          page === "Endpoints" ? (
            <Endpoints />
          ) : page === "Findings" ? (
            <Findings />
          ) : null
        ) : (
          <>
            <p>Inspect structural changes between JSON responses.</p>
            <div className="toolbar">
              <select
                aria-label="Load example"
                disabled={busy}
                value=""
                onChange={(e) => {
                  const pair =
                    examples[e.target.value as keyof typeof examples];
                  reset();
                  setBefore(JSON.stringify(pair[0], null, 2));
                  setAfter(JSON.stringify(pair[1], null, 2));
                }}
              >
                <option value="" disabled>
                  Load example
                </option>
                <option>Users</option>
                <option>Orders</option>
              </select>
              <button
                disabled={busy}
                onClick={() => {
                  reset();
                  setBefore("");
                  setAfter("");
                }}
              >
                Clear
              </button>
            </div>
            <div className="pair">
              {[
                { label: "Before", value: before, set: setBefore },
                { label: "After", value: after, set: setAfter },
              ].map((editor) => (
                <label key={editor.label}>
                  <span>
                    <Braces size={16} />
                    {editor.label}
                  </span>
                  <textarea
                    disabled={busy}
                    spellCheck={false}
                    placeholder="Paste JSON here"
                    value={editor.value}
                    onChange={(e) => {
                      reset();
                      editor.set(e.target.value);
                    }}
                  />
                </label>
              ))}
            </div>
            <div className="actions">
              <small>
                Use a list for multiple samples. Wrap a root array in an outer
                list.
              </small>
              <button
                className="primary"
                disabled={busy || !before.trim() || !after.trim()}
                onClick={submit}
              >
                {busy ? "Comparing…" : "Compare"} <ArrowRight size={15} />
              </button>
            </div>
            {error && <p role="alert">{error}</p>}
            {result && <Results result={result} />}
          </>
        )}
      </main>
    </div>
  );
}
