import { useEffect, useState } from "react";
import { request, type Dashboard } from "../api/client";

export function useLive<T>(path: string, revision = 0) {
  const [view, set] = useState<{ path: string; data?: T; error?: string }>({
    path: "",
  });
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const data = await request<T>(path, { signal: controller.signal });
        if (!controller.signal.aborted) set({ path, data });
      } catch (e) {
        if (!controller.signal.aborted) set({ path, error: message(e) });
      }
      if (!controller.signal.aborted) timer = setTimeout(poll, 3000);
    }
    poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [path, revision]);
  return view.path === path ? view : { path };
}
export const message = (e: unknown) =>
  e instanceof Error ? e.message : "Request failed.";
export function Pending({ error }: { error?: string }) {
  return error ? (
    <p role="alert">{error} Retrying…</p>
  ) : (
    <p role="status">Loading…</p>
  );
}
export function useAction() {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}
export function Stats() {
  const { data, error } = useLive<Dashboard>("/api/dashboard");
  if (!data) return <Pending error={error} />;
  const stats = [
    ["Endpoints monitored", data.endpoints_monitored],
    ["Responses analysed", data.responses_analysed],
    ["Endpoints with open drift", data.endpoints_with_open_drift],
    ["Open high-severity findings", data.open_high_severity_findings],
    ["Candidates awaiting approval", data.candidates_awaiting_approval],
    [
      "Last observation",
      data.last_observation_time
        ? new Date(data.last_observation_time).toLocaleString()
        : "None yet",
    ],
  ];
  return (
    <dl className="stats">
      {stats.map(([name, value]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
