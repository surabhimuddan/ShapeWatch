# From a response to a reviewed baseline

A reverse proxy receives a request on behalf of another server. Ask Drift for `/proxy/demo/users/1` and it looks up the demo project's configured base URL, forwards the request to the demo API, and returns that API's status, headers and response bytes. The caller can keep using the response while Drift learns its structure.

## Follow one request

1. `routes/proxy.py` looks up the project. `services/proxy.py` sends the request with the shared HTTPX client and measures the time spent outside the upstream call.
2. `services/ingest.py` checks the response media type, parses JSON and calls the existing inference engine. For example, an age of 21 contributes one number observation. A matching route template groups different user IDs under `/users/{id}`.
3. One SQLite transaction updates the variant, observation, candidate and any findings. A failure rolls back the transaction. The proxy can still deliver the upstream response.
4. `routes/variants.py` reads the resulting summaries. The report includes the variant, its current baselines and the findings recorded for that variant.

## What a version represents

The first observation starts candidate v1. Three responses with a numeric age give the age node three number observations. Approving freezes the shape and sample count for v1. A fourth response with a string age is compared against v1 and creates a high finding.

Start candidate v2 to learn a possible replacement. Incoming observations now do two jobs: build v2 and check for drift against active v1. Approving a nonempty v2 supersedes v1 and resolves v1’s open findings in the same transaction. The history still contains v1 for a version diff. Discarding a candidate leaves the active baseline available.

## Why counts stay meaningful

A UNIQUE constraint tells SQLite which columns identify one logical record. A GET returning 404 has a different variant from the same GET returning 200, even when both use JSON. A partial unique index limits each variant to one candidate and one active version while allowing multiple superseded versions.

An upsert inserts a row on first sight and updates it on a matching unique key. For observations, that key is the variant ID plus the shape hash. Two responses with different numeric ages can increment one observation row to two. A finding uses the baseline ID plus fingerprint, so the second occurrence of the same change updates its count and last-seen time.

## What crosses each connection

Hop-by-hop headers describe the current network connection. For example, `Connection: X-Temporary` means both Connection and X-Temporary must be removed before sending to the next server. The outgoing Host header comes from the configured destination. Redirects return to the caller for its own decision.

HTTPX automatically decompresses gzip responses. Advertising the upstream gzip encoding on the decoded bytes would make a client attempt a second decompression, and the compressed byte length would be wrong. Drift removes both upstream headers and constructs a response for the decoded body.

The proxy buffers ordinary HTTP responses. Analysis covers JSON bodies up to 5 MiB after decoding. Larger responses still pass through. Streaming responses, SSE, WebSockets and HTTP/2 push are outside v1.

## Try it in PowerShell

Use Python 3.11+ and start each terminal at the repository root. Terminal 1 runs the backend with a fresh temporary SQLite path for this exercise.

~~~powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
$env:DRIFT_DB_PATH = Join-Path $env:TEMP ("drift-" + [guid]::NewGuid() + ".db")
cd backend
..\.venv\Scripts\python -m pytest -q
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Terminal 2 runs the demo API.

~~~powershell
cd demo-api
..\.venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8001 --no-access-log
~~~

Terminal 3 sends the observations, approves the candidate and inspects the finding.

~~~powershell
$api = 'http://127.0.0.1:8000'
$demo = 'http://127.0.0.1:8001'
Invoke-RestMethod "$demo/scenario" -Method Post -ContentType application/json -Body '{"name":"original"}'
1..3 | ForEach-Object { Invoke-RestMethod "$api/proxy/demo/users/1" }
$v = ((Invoke-RestMethod "$api/api/variants") | Where-Object { $_.route_template -eq '/users/{id}' })
$detail = Invoke-RestMethod "$api/api/variants/$($v.id)"
$detail.candidate.sample_count   # 3
Invoke-RestMethod "$api/api/baselines/$($detail.candidate.id)/approve" -Method Post
Invoke-RestMethod "$demo/scenario" -Method Post -ContentType application/json -Body '{"name":"type_change"}'
Invoke-RestMethod "$api/proxy/demo/users/1"
(Invoke-RestMethod "$api/api/variants/$($v.id)/report?format=json").findings | Format-Table path_display,category,severity,occurrences
Invoke-RestMethod "$demo/scenario" -Method Post -ContentType application/json -Body '{"name":"original"}'
~~~

Look for age, type_changed, high, and one occurrence. Sending another changed response before restoring original increments that occurrence count.

In Bash, start the same services from the root in separate terminals:

~~~bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
cd backend
../.venv/bin/pytest -q
DRIFT_DB_PATH="$(mktemp -d)/drift.db" ../.venv/bin/uvicorn app.main:app --port 8000 --no-access-log
~~~

~~~bash
cd demo-api
../.venv/bin/uvicorn main:app --port 8001 --no-access-log
~~~

Use `curl http://127.0.0.1:8000/proxy/demo/users/1` for each GET and `curl -X POST` for approval. For the scenario switch use `curl -H 'Content-Type: application/json' -d '{"name":"type_change"}' http://127.0.0.1:8001/scenario`.

## Troubleshooting

- HTTP 502 means the upstream request failed. Check that the demo process is listening on port 8001.
- HTTP 409 on approval means the selected baseline needs to be a candidate with at least one observation. Read the variant detail again and send a sample if the candidate is empty.
- Unexpected existing versions usually mean an earlier run used the same SQLite file. Start the backend with the fresh database path in the walkthrough.

## Self-check

1. What groups requests for two different user IDs?
2. Why can a 404 response learn a different shape?
3. What happens to active v1 while v2 collects samples?
4. Which counter changes when the same finding repeats?
5. Why remove the upstream Content-Length after gzip decoding?

## Answers

1. The project's registered GET route template.
2. The response status participates in the variant's unique key.
3. v1 keeps its frozen shape and continues generating comparisons.
4. The matching finding's occurrences increase by one.
5. The compressed length described different bytes from the ones the proxy delivers.
