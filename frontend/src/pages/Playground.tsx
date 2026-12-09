import { useState } from "react";
import {
  request,
  change,
  type Variant,
  type Detail,
  type Baseline,
  type StoredFinding,
} from "../api/client";
import { useAction } from "../components/live";
import { FindingRows } from "./Findings";
import { BaselineView } from "./Endpoints";

type Project = { id: number; name: string; upstream_base_url: string };
const scenarios = [
  "type_change",
  "missing_field",
  "added_field",
  "null_value",
  "renamed_field",
  "nested_change",
  "array_item_change",
  "object_to_array",
];
const steps = [
  [
    "Send normal traffic",
    "Send three original user responses through the proxy to train the candidate.",
  ],
  [
    "Inspect candidate",
    "Read the observed schema and its sample count before approval.",
  ],
  [
    "Approve baseline",
    "Freeze the reviewed candidate so future responses can be compared against it.",
  ],
  ["Switch scenario", "Apply a structural change directly to the demo API."],
  [
    "Send changed request",
    "Proxy one user response and read the stored findings for this baseline.",
  ],
  ["Restore original", "Return the demo API to its original response shape."],
];
export function Playground() {
  const [step, next] = useState(0),
    [project, setProject] = useState<Project | null>(null),
    [baseline, setBaseline] = useState<Baseline | null>(null);
  const [variant, setVariant] = useState<number | null>(null),
    [scenario, setScenarioName] = useState(scenarios[0]),
    [rows, setFindings] = useState<StoredFinding[] | null>(null);
  const action = useAction();
  async function demo() {
    const demo = (await request<Project[]>("/api/projects")).find(
      (p) => p.name === "demo",
    );
    if (!demo) throw new Error("Demo project is unavailable.");
    setProject(demo);
    return demo;
  }
  async function setScenario(p: Project, name: string) {
    await change(
      "/scenario",
      "POST",
      { name },
      p.upstream_base_url.replace(/\/$/, ""),
    );
  }
  async function findVariant(p: Project) {
    return (await request<Variant[]>("/api/variants?project_id=" + p.id)).find(
      (v) =>
        v.method === "GET" &&
        v.route_template === "/users/{id}" &&
        v.status_code === 200 &&
        v.media_type === "application/json",
    );
  }
  async function execute(index: number) {
    const p = project ?? (await demo());
    if (index === 0) {
      await setScenario(p, "original");
      const prior = await findVariant(p);
      if (
        prior &&
        !(await request<Detail>("/api/variants/" + prior.id)).candidate
      )
        await change("/api/variants/" + prior.id + "/candidate", "POST");
      for (let i = 0; i < 3; i++) await request("/proxy/demo/users/1");
      const v = await findVariant(p);
      if (!v) throw new Error("No monitored user variant was recorded.");
      setVariant(v.id);
      setBaseline(null);
      setFindings(null);
    } else if (index === 1) {
      const detail = await request<Detail>("/api/variants/" + variant);
      if (!detail.candidate)
        throw new Error(
          "Candidate is unavailable. Restart with normal traffic.",
        );
      setBaseline(detail.candidate);
    } else if (index === 2) {
      const current = await request<Detail>("/api/variants/" + variant);
      if (current.active?.id !== baseline?.id)
        await change("/api/baselines/" + baseline!.id + "/approve", "POST");
    } else if (index === 3) await setScenario(p, scenario);
    else if (index === 4) {
      await request("/proxy/demo/users/1");
      const list = await request<StoredFinding[]>(
        "/api/findings?variant_id=" + variant,
      );
      setFindings(list.filter((f) => f.baseline_id === baseline?.id));
    } else await setScenario(p, "original");
    next(index + 1);
  }
  return (
    <>
      <p>Follow one user response from observation to drift review.</p>
      <ol className="steps">
        {steps.map(([title, help], i) => (
          <li key={title} aria-current={i === step ? "step" : undefined}>
            <div className="step-index">{i + 1}</div>
            <div>
              <h3>{title}</h3>
              <p>{help}</p>
              {i === 1 && baseline && <BaselineView row={baseline} />}
              {i === 3 && (
                <select
                  aria-label="Demo scenario"
                  value={scenario}
                  disabled={step !== 3 || action.busy}
                  onChange={(e) => setScenarioName(e.target.value)}
                >
                  {scenarios.map((s) => (
                    <option key={s} value={s}>
                      {s.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              )}
              {i === 4 && rows && <FindingRows rows={rows} />}
              {(i === step || (i === 5 && step < 5)) && (
                <button
                  className={i === step ? "primary" : ""}
                  disabled={action.busy}
                  onClick={() => action.run(() => execute(i))}
                >
                  {title}
                </button>
              )}
            </div>
          </li>
        ))}
      </ol>
      {action.busy && <p role="status">Contacting services…</p>}
      {action.error && <p role="alert">{action.error}</p>}
      {step === 6 && (
        <>
          <p role="status">Original scenario restored.</p>
          <button
            onClick={() => {
              next(0);
              setBaseline(null);
              setFindings(null);
            }}
          >
            Run again
          </button>
        </>
      )}
    </>
  );
}
