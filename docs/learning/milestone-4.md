# Review a live API change

The header counts observations from the database. Endpoints lets you inspect what Drift has learned and approve a candidate. Findings lets you review structural changes. Playground connects these screens by generating real traffic.

## Follow the data

1. Playground.tsx reads the seeded demo project's upstream URL. It posts a scenario name directly to that server and sends user requests through Drift's proxy. Only the proxied requests enter the monitoring pipeline.
2. The proxy infers a schema and commits observations or findings to SQLite. The candidate review shows the inferred types and the fraction of parent objects containing each field. For example, a field seen in two of three parent objects has 66.7% presence.
3. Endpoints.tsx and Findings.tsx read the stored results through api/client.ts. Approve posts the candidate ID. Acknowledge and Resolve patch a finding's review status. Each successful action refreshes the affected view.
4. The export button fetches the variant report and offers a JSON download. Open the file and compare its finding ID and occurrence count with the review screen.

**Polling.** A page repeats a read three seconds after the previous read finishes. This lets an observation made by another client show up while the page is open. Leaving the page or changing a filter cancels its previous request and timer, so a late response cannot replace the new selection.

**Review state.** Acknowledging a finding records that someone has seen it. Resolving records a review decision. Neither action edits the schema or erases how often the change was observed.

**End-to-end testing.** The test starts two HTTP servers bound to local ports and uses a temporary SQLite database. It performs three normal requests, approves the candidate, switches scenarios, and checks that the high finding returned by the findings API also appears in the exported report.

## Start and verify

Use three terminals from the repository root. For a two-minute rehearsal, use a fresh temporary database so earlier traffic does not affect the sample counts.

In PowerShell, use terminal 1 for Drift:

~~~powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
$env:DRIFT_DB_PATH = Join-Path $env:TEMP ("drift-" + [guid]::NewGuid() + ".db")
cd backend
..\.venv\Scripts\python -m pytest -q
..\.venv\Scripts\python -m uvicorn app.main:app --port 8000 --no-access-log
~~~

In terminal 2 run the demo:

~~~powershell
cd demo-api
..\.venv\Scripts\python -m uvicorn main:app --port 8001 --no-access-log
~~~

In Bash, the equivalent terminal 1 commands are:

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
cd backend
../.venv/bin/python -m pytest -q
DRIFT_DB_PATH="$(mktemp -d)/drift.db" ../.venv/bin/python -m uvicorn app.main:app --port 8000 --no-access-log
~~~

In Bash terminal 2:

~~~bash
cd demo-api
../.venv/bin/python -m uvicorn main:app --port 8001 --no-access-log
~~~

In terminal 3, either shell:

~~~sh
cd frontend
npm ci
npm run build
npm run dev -- --port 5173 --strictPort
~~~

Open http://127.0.0.1:5173.

## Two-minute click-through

| Time | Click and check |
|---|---|
| 0:00–0:15 | Open **Compare**, load **Users**, click **Compare**, inspect age, then **Clear**. Open **Endpoints** and **Findings** and check their empty states. |
| 0:15–0:40 | Open **Playground**. Click **Send normal traffic**, **Inspect candidate**, then **Approve baseline**. Expect three samples. Select **type change** and click **Switch scenario**, **Send changed request**, then **Restore original**. Look for a high finding on age. |
| 0:40–1:00 | Open **Endpoints**, click **/users/{id}**, and inspect the active schema, presence, v1 history and finding. Click **Export JSON**, open the download and locate age. Click **← All endpoints**. |
| 1:00–1:30 | Open **Findings**. Choose **high**, **open**, and the user endpoint. Click **Acknowledge**. The row leaves the open filter. Select **acknowledged**, click **Resolve**, then select **resolved** to see the same row and occurrence count. Check the header's open-high count after a poll. |
| 1:30–2:00 | Return to **Playground**, click **Run again**, then **Send normal traffic** and **Inspect candidate**. Open the user endpoint and click **Approve candidate**. Confirm v2 is active and v1 superseded. Return to **Playground** and click **Restore original** to finish early. |

## Troubleshooting

- A dashboard error usually means the frontend cannot reach Drift. Check the backend process and frontend VITE_API_URL, then allow one poll to retry.
- If normal traffic or scenario switching fails, check the demo process on port 8001 and use frontend port 5173 so the configured CORS origin matches.
- If a row disappears after acknowledgment, choose **acknowledged** or **All statuses**. The server keeps the finding and its occurrence count.

## Self-check

1. Which service receives the scenario switch?
2. What happens to the old request when a severity filter changes?
3. Why can a field have 100% presence even when its parent is sometimes null?
4. What survives restoring the original demo scenario?
5. How does the end-to-end test check persistence of a finding across HTTP requests?

## Answers

1. The demo API receives the scenario POST directly.
2. The view cancels it and loads the newly filtered result.
3. The denominator counts observations where that parent was an object.
4. Observations, baseline versions and findings remain in Drift's database.
5. After the proxied response, the test reads the finding and then fetches the JSON report independently and verifies the records agree.
