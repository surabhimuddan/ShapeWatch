# API Drift Guard — Specification (v1)

> Catch API changes before they break your app.

Drift learns what your JSON API responses normally look like and tells you when
their **structure** changes: a field disappears, a type changes, a null shows
up, a field gets renamed. It needs no OpenAPI spec. It learns from real traffic
or pasted samples, runs entirely on your machine, and stores structure only,
never values.

**Honest limit:** Drift detects structural changes and estimates risk. It
cannot prove a frontend will break. That requires knowing how the frontend uses
each field.

---

## 1. Scope

### MVP (must ship)

| # | Feature | Why |
|---|---|---|
| 1 | Schema inference engine (multi-sample) | The core algorithm |
| 2 | Comparator + severity + rule-based explanations | The core value |
| 3 | `POST /api/compare` and `POST /api/infer` | Usable with no setup |
| 4 | CLI: `infer` and `check` (non-zero exit on drift) | Makes it useful in CI |
| 5 | SQLite: projects, endpoint variants, observations, baselines, findings | Memory |
| 6 | Candidate → approved, versioned baselines | Review workflow |
| 7 | Demo API with switchable scenarios | Judges can try it in 2 minutes |
| 8 | Reverse proxy for configured local upstreams | Live monitoring |
| 9 | Frontend: Compare, Endpoints (+ detail), Findings, Playground | The demo |
| 10 | Tests, README, CI, one-command dev script | Credibility |

**Submission cut line:** features 1–4 plus the Compare page is already a
complete, submittable project. Everything after that makes it stronger.

### Stretch (only after the MVP works end to end)

- Charts: findings over time, severity breakdown, field presence bars
- HTML report export (JSON export is in the MVP)
- Automatic route templating (`/users/42` → `/users/{id}`)
- Export a baseline as JSON Schema

### Explicit non-goals for v1

Auth, multi-user, cloud deploy of the proxy, LLMs/RAG, request-body drift,
streaming/WebSocket/SSE, GraphQL-specific handling, Docker.

---

## 2. Tech stack (fixed — ask before adding anything)

**Backend:** Python 3.11+, FastAPI, Uvicorn, HTTPX, SQLAlchemy 2.x, SQLite,
Pydantic v2, Pytest. Standard library `difflib` for rename similarity.

**Frontend:** React + TypeScript + Vite, Tailwind CSS, Lucide icons. Recharts
only for stretch charts.

**Tooling:** Git, GitHub Actions, npm, venv.

---

## 3. Repository layout

```
api-drift-guard/
├── AGENTS.md
├── README.md
├── .gitignore
├── .env.example
├── scripts/
│   └── dev.py                 # starts backend, demo API, frontend together
├── backend/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, routers
│   │   ├── config.py          # settings from env
│   │   ├── database.py        # engine, session
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── cli.py             # python -m app.cli
│   │   ├── core/              # PURE functions, no DB, no HTTP
│   │   │   ├── paths.py       # path type + display formatting
│   │   │   ├── inference.py   # infer + merge
│   │   │   ├── comparator.py  # compare -> findings
│   │   │   ├── severity.py
│   │   │   └── suggestions.py
│   │   ├── services/
│   │   │   ├── ingest.py      # observation -> variant -> candidate/compare -> findings
│   │   │   ├── baselines.py
│   │   │   ├── proxy.py
│   │   │   └── reports.py
│   │   └── routes/
│   │       ├── compare.py
│   │       ├── projects.py
│   │       ├── variants.py
│   │       ├── baselines.py
│   │       ├── findings.py
│   │       ├── dashboard.py
│   │       └── proxy.py
│   └── tests/
├── demo-api/
│   ├── main.py
│   └── scenarios.py
├── frontend/
│   └── src/{api,components,pages,types}/ App.tsx main.tsx
├── examples/                  # sample JSON for Compare page + CLI
└── docs/
    ├── spec.md
    ├── progress.md
    ├── architecture.md
    └── api.md
```

Rule: `core/` has **no imports** from FastAPI, SQLAlchemy or HTTPX. It is plain
Python and is 100% unit-testable.

---

## 4. The schema format (most important section)

Every inferred schema is a tree of **SchemaNode**s, serialised as plain JSON.

```jsonc
{
  "seen": 3,                    // times a value existed at this position (null counts)
  "types": {                    // JSON type -> how many times observed
    "object": 3                 // one of: object, array, string, number, boolean, null
  },
  "properties": {               // only when "object" was observed
    "name":  { "seen": 3, "types": {"string": 3} },
    "phone": { "seen": 2, "types": {"string": 2} },
    "age":   { "seen": 3, "types": {"number": 2, "null": 1} }
  },
  "items": null,                // only when "array" was observed: merged element schema
  "empty_arrays": 0             // arrays observed with zero elements
}
```

`samples` (the total number of documents merged) is stored next to the root
schema, not inside every node.

### Rules

- **Types:** `bool` is checked before `int`/`float`, because in Python
  `isinstance(True, int)` is `True`. `int` and `float` both map to `number`.
- **Null vs missing:** `null` is a type value inside `types`. A missing key
  simply doesn't add to that child's `seen`.
- **Presence** of a property = `child.seen / parent.types["object"]`. It is
  measured against how often the parent *was an object*, never against the
  total sample count. That way a nested field isn't counted as absent when its
  parent was missing or null.
- **Arrays:** every element of every array merges into one `items` node.
  Element presence is `items.properties[k].seen / items.types["object"]`.
  For speed, inspect at most `MAX_ARRAY_ITEMS = 50` elements per array.
- **Empty arrays** increment `empty_arrays` and say nothing about element type.
- **Depth limit:** stop descending past `MAX_DEPTH = 32`, and record that the
  limit was hit.
- **Key order** never matters (dicts).
- **Merge is associative:** `merge(merge(a, b), c) == merge(a, merge(b, c))`.
  Test this.

### Core functions (`core/inference.py`)

```python
def infer(value: Any) -> SchemaNode            # schema of one JSON document
def merge(a: SchemaNode, b: SchemaNode) -> SchemaNode
def infer_many(values: list[Any]) -> InferredSchema   # {"samples": n, "root": node}
def schema_hash(root: SchemaNode) -> str       # sha256 of the *shape* (counts ignored)
```

`schema_hash` ignores counts, so two responses with the same shape share an
observation row.

### Paths (`core/paths.py`)

Internally a path is a tuple of segments. A segment is either a `str` key or
the sentinel `ITEMS` (array elements). This can never collide, even with keys
like `"a.b"`, `"[]"` or `"*"`.

Stored as JSON: `["user", "name"]`, `["orders", {"items": true}, "id"]`.

Displayed like JavaScript, so frontend developers recognise it:
`user.name` · `orders[].id` · `meta["content-type"]` · `["first name"]` · `(root)`

---

## 5. Comparison rules (`core/comparator.py`)

`compare(baseline: InferredSchema, current: InferredSchema) -> list[Finding]`

`current` is usually one response, but it can be several merged samples.

Walk both trees together. At each position present in both:

| Situation | Category | Severity |
|---|---|---|
| Baseline was only object, current only array (or vice versa) | `structure_changed` | high — **do not recurse** |
| Non-null type sets share nothing (e.g. `number` → `string`) | `type_changed` | high — do not recurse into children |
| Current adds a non-null type alongside baseline types | `type_variant_added` | medium |
| Current has `null`, baseline never did | `null_introduced` | medium |
| Current has `null`, baseline did too | — (no finding) | — |
| Property with presence = 100% in baseline, missing in current | `field_missing` | high |
| Property with presence < 100% in baseline, missing in current | `optional_field_absent` | info |
| Property in current, never in baseline | `field_added` | low |
| Exactly one missing + one added sibling, same type set, name similarity ≥ 0.5 (or the only pair) | `possible_rename` | info — always shown as a *suggestion* |
| Current array empty | — skip, no evidence | — |

Nullability is **not** a type change: `boolean` → `null` is `null_introduced`
(medium), not `type_changed`.

**Confidence.** Every finding includes `baseline_samples`. If the baseline has
fewer than `MIN_CONFIDENT_SAMPLES = 3`, set `confidence: "low"` and say so in
the explanation ("seen in 2 of 2 samples").

**No duplicate noise.** When a parent is `structure_changed`, `type_changed` or
`field_missing`, report nothing beneath it.

### Finding shape

```json
{
  "path": ["user", "age"],
  "path_display": "user.age",
  "category": "type_changed",
  "severity": "high",
  "previous_types": ["number"],
  "current_types": ["string"],
  "presence_before": 1.0,
  "baseline_samples": 5,
  "confidence": "normal",
  "explanation": "user.age was always a number (5 of 5 samples) and is now a string.",
  "suggestion": "Check arithmetic, comparisons and sorting that use user.age. \"20\" + 1 is \"201\" in JavaScript.",
  "fingerprint": "sha256(...)"
}
```

`fingerprint = sha256(path_json + category + sorted(previous) + sorted(current))`.
It is used to group repeats.

Severity ordering: `high > medium > low > info`. A report's overall status is
`no_drift` or `drift_detected`, plus counts per severity.

Suggestions come from a rules table in `suggestions.py` keyed by category and
type pair. No LLM.

---

## 6. Data model (SQLite via SQLAlchemy)

```
projects
  id, name (unique, slug), upstream_base_url, created_at

route_templates
  id, project_id → projects, method, template     -- e.g. GET /users/{id}

endpoint_variants          -- the unit a baseline belongs to
  id, project_id, method, route_template, status_code, media_type,
  first_seen, last_seen, observation_count
  UNIQUE(project_id, method, route_template, status_code, media_type)

observations               -- deduplicated by shape
  id, variant_id, schema_hash, schema_json, count, first_seen, last_seen
  UNIQUE(variant_id, schema_hash)

baselines
  id, variant_id, version (int, per variant), status: candidate|active|superseded,
  schema_json, sample_count, created_at, approved_at
  -- at most one candidate and one active per variant

findings                   -- one row per distinct change, not per request
  id, variant_id, baseline_id, fingerprint, category, severity,
  path_json, path_display, previous_types, current_types,
  explanation, suggestion, confidence,
  occurrences, first_seen, last_seen,
  review_status: open|acknowledged|resolved
  UNIQUE(baseline_id, fingerprint)
```

Never stored: raw bodies, values, headers, cookies, query strings.

A path that matches no route template is stored as the literal path.

---

## 7. Baseline lifecycle

```
first observation of a variant
        │
        ▼
 candidate (v1) ── every new observation merges in ──┐
        │                                            │
   user clicks "Approve"                             │
        ▼                                            │
 active (v1) ◄───────────────────────────────────────┘
        │
 each observation: compare(active, observation)
   → upsert findings (occurrences += 1, last_seen = now)
        │
 user clicks "Start new candidate"  → candidate v2 (empty), observations
                                      merge into it AND keep being compared
 user clicks "Approve v2"           → v2 active, v1 superseded,
                                      v1's open findings → resolved
```

An active baseline is never modified or overwritten.

---

## 8. Ingest pipeline (`services/ingest.py`)

`ingest(project, method, raw_path, status_code, media_type, body_bytes)`:

1. If the media type isn't `application/json` or `*+json`, skip.
2. Parse JSON. If invalid, skip and count it in an `invalid_json` counter.
3. Resolve the route template, then upsert the `endpoint_variant`.
4. Run `infer(body)`, then `schema_hash`, then upsert the observation (`count += 1`).
5. If there's a candidate, merge into it.
6. If there's an active baseline, compare and upsert findings.
7. Return a summary. Drop the body and never log it.

Used by both the proxy and `POST /api/observations`.

---

## 9. HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | `{"status":"ok","application":"Drift"}` |
| POST | `/api/infer` | `{samples:[...]}` → inferred schema (not stored) |
| POST | `/api/compare` | `{before: json \| [json], after: json \| [json]}` → report (not stored) |
| POST/GET | `/api/projects` | create / list |
| POST | `/api/projects/{id}/routes` | add a route template |
| GET | `/api/variants?project_id=` | list variants with status + open finding counts |
| GET | `/api/variants/{id}` | detail: active + candidate baseline, field presence table |
| POST | `/api/observations` | manual ingest (body not stored) |
| POST | `/api/variants/{id}/candidate` | start a new candidate |
| DELETE | `/api/variants/{id}/candidate` | discard the candidate |
| POST | `/api/baselines/{id}/approve` | promote candidate → active |
| GET | `/api/variants/{id}/baselines` | version history |
| GET | `/api/baselines/{a}/diff/{b}` | compare two versions |
| GET | `/api/findings?variant_id=&severity=&status=` | list |
| PATCH | `/api/findings/{id}` | `{review_status}` |
| GET | `/api/dashboard` | real counts (see §11) |
| GET | `/api/variants/{id}/report?format=json` | export (html = stretch) |
| ANY | `/proxy/{project}/{path:path}` | reverse proxy |

Errors always use `{"error": {"code": "...", "message": "..."}}`.
CORS allows only `http://localhost:5173` and `http://127.0.0.1:5173`.
Request JSON is limited to 2 MB.

---

## 10. Reverse proxy

`/proxy/demo/users/1` forwards to `<project.upstream_base_url>/users/1`.

- The upstream comes **only** from the project row. Reject unknown projects with 404.
- Forward the method, query string, body and headers, minus hop-by-hop headers
  (`connection, keep-alive, proxy-*, te, trailer, transfer-encoding, upgrade`)
  and `host`.
- `follow_redirects=False`. Pass redirects back to the client as they are.
- Timeout 10 s. If the upstream is down, return `502` with the standard error body.
- Response size cap 5 MB for analysis. Larger bodies pass through without analysis.
- **Gzip gotcha:** HTTPX decompresses the body, so remove `content-encoding`
  and `content-length` from the response headers before returning it.
- Ingest runs inside `try/except`. **A monitoring error must never break the
  upstream response.** Log the error (without the body) and return the response.
- Measure and log the overhead added per request (target < 10 ms for small bodies).
- Not supported, and documented as such: streaming, SSE, WebSockets, HTTP/2 push.

---

## 11. Frontend (4 pages + header stats)

Dark, technical, readable. Severity is always shown as **icon + text label +
colour**, never colour alone. Every page has loading, empty and error states.
Data refreshes by polling every 3 s on the Endpoints and Findings pages.

**Header stats** (from `/api/dashboard`, all real): endpoints monitored,
responses analysed, endpoints with open drift, open high-severity findings,
candidates awaiting approval, last observation time.

1. **Compare.** Two JSON editors side by side, an "Load example" dropdown (from
   `examples/`), Clear, Compare. The result is a findings table plus a
   before/after tree with changed paths highlighted. Nothing is stored.
2. **Endpoints.** A table of variants (method, route, status, baseline
   version, sample count, open findings). The detail view shows the active
   schema tree with presence %, the candidate (if any) with an **Approve**
   button, version history, findings, and an export button.
3. **Findings.** All findings, with filters for severity, status and
   endpoint. Actions: acknowledge, resolve. Each row shows its occurrence count.
4. **Playground.** A guided 6-step flow:
   send normal requests → see the candidate → approve → pick a scenario on the
   demo API → send a request through Drift → see the findings → restore.
   Each step has one sentence explaining what's happening.

---

## 12. Demo API (port 8001)

Fictional data only. Endpoints: `GET /users/{id}`, `GET /products/{id}`,
`GET /orders/{id}` (the order has a nested `customer` object and an `items` array).

`POST /scenario {"name": ...}` and `GET /scenario` control a global in-memory scenario:

`original`, `missing_field`, `added_field`, `type_change`, `null_value`,
`renamed_field`, `nested_change`, `array_item_change`, `object_to_array`.

The values vary on each request (different names and prices) so you can see
that value changes don't count as drift. CORS is open to the frontend origin
only. On startup, Drift seeds a project named `demo` pointing at
`http://127.0.0.1:8001`, with route templates for these three endpoints.

---

## 13. CLI

```bash
python -m app.cli infer examples/users/*.json -o baseline.json
python -m app.cli check baseline.json response.json --fail-on high
# prints the findings table; exit code 1 if any finding is at or above --fail-on
```

The CI workflow includes a job that starts the demo API, fetches
`/users/1`, and runs `check` against a committed baseline. This shows the tool
working as a real CI gate.

---

## 14. Testing checklist

Core: identical documents · same shape, different values · bool vs number ·
int vs float = number · added / missing / optional-missing · type change ·
null introduced vs already nullable · nested object · array of objects ·
mixed arrays · empty array · empty object · root scalar · root array · keys
with `.` `/` `[]` spaces and unicode · merge associativity · presence
relative to parent · object→array suppresses children · rename suggestion ·
low-confidence flag · fingerprint stability.

Services/API: variant isolation by status code · observation dedup by hash ·
candidate merge · approve → versioning, supersede, resolve findings · finding
upsert increments occurrences · persistence across a fresh engine · invalid
JSON → 422 · no raw values in the DB (scan the DB file for a known secret
value) · dashboard counts.

Proxy: forwards status/headers/body · strips hop-by-hop headers · upstream
down → 502 · non-JSON passes through without analysis · ingest exception
still returns the upstream response · unknown project → 404.

End to end: demo `original` ×3 → approve → `type_change` → request through the
proxy → a high finding is stored → the JSON report contains it.

---

## 15. Known limitations (put in the README)

- Structure is inferred from what was observed, so "always observed" doesn't
  mean "guaranteed".
- Few samples mean low confidence. Drift shows the sample counts.
- Integer vs float is not distinguished.
- No request-body drift and no streaming in v1.
- Route templates are manual in v1.
- Severity is a heuristic estimate of risk, not proof of breakage.
