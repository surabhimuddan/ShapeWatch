# Drift · API Drift Guard

Catch changes in the JSON your frontend actually receives. Give Drift a few sample responses or send requests through its local proxy. It learns field names, types and presence, then shows where a later response departs from the reviewed shape.

## The Blush story

Imagine Blush, a storefront whose checkout adds up product prices. Its API starts returning the string `"20"` where checkout used to receive the number `20`. The request still succeeds, but JavaScript addition can now concatenate a price with the running total. With samples from both versions, Drift points the reviewer to the price field and the change from number to string.

## Try it locally

From the repository root, install Python 3.11 or later and Node.js 22 with npm. The three services use loopback ports 8000, 8001 and 5173.

**PowerShell**

~~~powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
.\.venv\Scripts\python scripts/dev.py
~~~

**Bash**

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
.venv/bin/python scripts/dev.py
~~~

Open the workspace at http://127.0.0.1:5173. For a first comparison, choose **Load example → Users → Compare**. To try live monitoring, open **Playground**, send the normal traffic, inspect and approve the candidate, then apply **type change**. Send the changed request to see the high finding on `age`, then restore the original scenario. Ctrl+C in the launcher terminal stops the three services.

The launcher creates the database at `backend/drift.db` by default. Set the process environment variable `DRIFT_DB_PATH` to select another file. The frontend reads `VITE_API_URL` at startup or build time and defaults to http://127.0.0.1:8000.

## Features

- **Compare** pasted samples, inspect highlighted schema trees and read rule-based suggestions.
- **Monitor** configured upstreams by route, HTTP method, status and media type. SQLite stores structural observations, versions and review history.
- **Approve** a candidate baseline, review findings by severity and occurrence count, and export the endpoint report as JSON.
- **Automate** a severity threshold with the CLI and a checked-in baseline. All workflows run locally without paid services.

## Screenshots

| View | Planned capture |
|---|---|
| Compare | Placeholder — a numeric age becoming a string in the two schema trees |
| Endpoints | Placeholder — candidate presence percentages and approved version |
| Findings | Placeholder — the high age finding with its occurrence count |
| Playground | Placeholder — the scenario switch and observed result |

## Architecture

~~~mermaid
flowchart LR
    UI[React workspace] --> API[FastAPI]
    UI -->|switch scenario| Demo[Demo API]
    API --> Proxy[Configured reverse proxy]
    Proxy --> Demo
    Proxy --> Ingest[Ingest transaction]
    API -->|manual observation| Ingest
    CLI[CLI] --> Core[Inference and comparison]
    API -->|pasted samples| Core
    Ingest --> Core
    Ingest --> DB[(SQLite)]
    API -->|read and review| DB
~~~

See the [architecture notes](docs/architecture.md) and [HTTP reference](docs/api.md).

## CLI

Run from `backend/` after quick start. Each input file is one JSON document. These examples learn from the three original user fixtures, then check the changed user. The last command intentionally exits 1 for high drift.

~~~powershell
cd backend
..\.venv\Scripts\python -m app.cli infer "../examples/users/*.json" -o "$env:TEMP/drift-baseline.json"
..\.venv\Scripts\python -m app.cli check "$env:TEMP/drift-baseline.json" ../examples/changed-user.json --fail-on high
~~~

~~~bash
cd backend
../.venv/bin/python -m app.cli infer '../examples/users/*.json' -o /tmp/drift-baseline.json
../.venv/bin/python -m app.cli check /tmp/drift-baseline.json ../examples/changed-user.json --fail-on high
~~~

Choose `info`, `low`, `medium` or `high`. Exit 0 means every finding fell below the threshold or there were no findings. Exit 1 means at least one reached it. Argument and input-file errors normally exit 2. CI checks a live demo response against the [reviewed demo baseline](examples/demo-user-baseline.json).

## Tests

From the repository root after setup:

~~~powershell
Push-Location backend
..\.venv\Scripts\python -m pytest -q
Pop-Location
npm --prefix frontend run build
~~~

~~~bash
(cd backend && ../.venv/bin/python -m pytest -q)
npm --prefix frontend run build
~~~

The backend suite includes a two-server HTTP test with a temporary database. The frontend build checks TypeScript and creates the production bundle. GitHub Actions also starts the demo API and runs the CLI gate on its actual response.

## Choosing a tool

| Approach | Input | Question it answers |
|---|---|---|
| Drift | Observed JSON and a reviewed baseline | Which observed fields, types or presence patterns changed? |
| Spec diff | Two versions of a declared API specification | Which documented operations or schemas changed? |
| Contract testing | Executable consumer expectations and provider responses | Does this provider satisfy this consumer's agreed behavior? |

A team can use all three. For example, Drift can surface a newly nullable field in traffic and a consumer contract can pin down what checkout must do when it receives null.

## Known limitations

- A field present in every sample may still be optional. Fewer than three baseline samples yields low confidence.
- Integers and floats share the JSON number type. Inference examines up to 50 elements per array and records a depth limit at 32.
- Monitoring covers JSON response structure. Request-body drift, streaming, SSE, WebSockets and HTTP/2 push are outside v1. Responses above 5 MiB decoded pass through without analysis.
- Route templates are registered manually. Unmatched paths are recorded literally.
- Severity estimates risk. Establishing whether a frontend breaks requires checking how the consumer uses that field.

## Roadmap

The five MVP milestones are implemented. Stretch work includes trend charts, HTML report export, automatic route templating and JSON Schema export. Screenshot capture and a proxy overhead benchmark remain open. [Progress and decisions](docs/progress.md)
