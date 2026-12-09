# Codex cloud tasks

Run these **one at a time**. Each task produces one pull request.
After each PR: read `docs/learning/milestone-N.md`, skim the code, merge the
PR, and only then start the next task (so Codex builds on merged code).

| Task | Milestone | Result |
|---|---|---|
| 1 | Setup + schema inference engine | Inference works, tested |
| 2 | Comparator + compare API + CLI + Compare page | ⭐ Submittable project |
| 3 | Database, baselines, demo API, reverse proxy | Live monitoring works |
| 4 | Endpoints, Findings, Playground pages + end-to-end test | Full demo |
| 5 | README, CI, dev script, final polish | Ready to submit |

---

## Task 1 — Setup + inference

```
Read AGENTS.md and docs/spec.md fully. Do Milestone 1 only.

1. Create the folder layout from spec §3 (later-milestone modules can be empty
   with a docstring), .gitignore (Python, Node, .venv, *.db, .env), .env.example,
   backend/requirements.txt + requirements-dev.txt (pinned stable versions),
   and docs/progress.md with a checklist of all 5 milestones plus a
   "Decisions" section.
2. FastAPI app with GET /api/health returning {"status":"ok","application":"Drift"}.
3. core/paths.py exactly as in spec §4 (ITEMS sentinel, JSON form, display form).
4. core/inference.py exactly as in spec §4: infer, merge, infer_many, schema_hash.
5. Tests: health, paths (keys with . / [] spaces and unicode), and every core
   inference case in spec §14 that applies to inference (bool vs number,
   int/float, null vs missing, presence relative to parent, nested objects,
   arrays of objects, mixed arrays, empty array, empty object, root scalar,
   root array, merge associativity, schema_hash ignoring counts and values).
6. Write docs/learning/milestone-1.md per AGENTS.md. Explain the recursion in
   infer() and merge() really carefully; this is the part the owner must master.
7. Run pytest and put the real output in the PR description.
```

## Task 2 — Comparator, compare API, CLI, Compare page ⭐

```
Read AGENTS.md and docs/spec.md fully. Milestone 1 is merged. Do Milestone 2 only.

1. core/severity.py, core/suggestions.py and core/comparator.py implementing
   EVERY rule in the spec §5 table, plus duplicate suppression, the confidence
   flag, possible_rename and fingerprints.
2. tests/test_comparator.py covering each row of the §5 table and the rest of
   the core items in spec §14.
3. POST /api/infer and POST /api/compare (spec §9): Pydantic models, 2 MB
   limit, standard error shape, narrow CORS.
4. app/cli.py with `infer` and `check --fail-on` (spec §13), plus tests for
   exit codes.
5. examples/: 3 user samples, a changed user, a nested order, a changed order.
6. frontend/: Vite + React + TypeScript + Tailwind + Lucide. Build the app
   shell (sidebar; pages not built yet show a clear "coming soon" state, not
   fake data) and the full Compare page from spec §11. Typed client in
   src/api/client.ts, with the base URL from VITE_API_URL.
7. Run pytest and npm run build. Put the real output in the PR.
8. Write docs/learning/milestone-2.md. Explain the parallel tree walk and set
   difference with the spec's examples.
```

## Task 3 — Database, baselines, demo API, proxy

```
Read AGENTS.md and docs/spec.md fully. Milestones 1–2 are merged. Do Milestone 3 only.

1. Spec §6–§8: SQLAlchemy models with the UNIQUE constraints, database.py
   (SQLite path from config), services/ingest.py, services/baselines.py, and
   the routes for projects, route templates, variants, observations,
   candidate/approve, baseline history and diff, findings (list + PATCH),
   dashboard, and the JSON report. Seed the `demo` project on startup.
2. demo-api/ exactly as in spec §12, with values varying per request and every
   scenario changing the real response.
3. Reverse proxy per EVERY bullet in spec §10 (shared httpx.AsyncClient via
   lifespan, hop-by-hop header stripping, no redirects, timeout, size cap,
   gzip header fix, and monitoring errors never breaking the response).
4. Tests: all Services/API and Proxy items in spec §14 (use
   httpx.MockTransport for the proxy tests), including "no raw values in the
   DB" and persistence with a fresh engine.
5. Run pytest and npm run build. Real output in the PR.
6. docs/learning/milestone-3.md: explain the baseline lifecycle, upserts and
   UNIQUE constraints, what a reverse proxy is, hop-by-hop headers, and the
   gzip gotcha. Include a manual PowerShell walkthrough: 3 requests through
   /proxy/demo/users/1 → approve → switch to type_change → see the finding.
```

## Task 4 — Remaining pages + end-to-end test

```
Read AGENTS.md and docs/spec.md fully. Milestones 1–3 are merged. Do Milestone 4 only.

1. Frontend per spec §11: header stats from /api/dashboard, the Endpoints page
   + detail view (schema tree with presence %, candidate + Approve, version
   history, findings, export), the Findings page with filters and actions, and
   the Playground guided 6-step flow (calls the demo API's /scenario
   directly). Poll every 3 s where the spec says so. Use real data only;
   include loading, empty and error states; every button works; severity is
   shown as icon + label + colour.
2. The end-to-end test from spec §14.
3. Run pytest and npm run build, and fix type errors. Real output in the PR.
4. docs/learning/milestone-4.md, including a 2-minute click-through script
   that checks every button.
```

## Task 5 — Docs, CI, polish

```
Read AGENTS.md and docs/spec.md fully. Milestones 1–4 are merged. Do Milestone 5 only.

1. scripts/dev.py: cross-platform, starts backend + demo API + frontend,
   prefixes their logs, and stops all of them on Ctrl+C.
2. README.md: pitch, the Blush story (3–4 sentences), a screenshots section
   with placeholders, features, an architecture mermaid diagram, quick start
   (PowerShell + bash), CLI usage, tests, known limitations (spec §15), how
   Drift differs from spec-diff and contract-testing tools, and a roadmap.
3. docs/architecture.md and docs/api.md matching the real routes.
4. .github/workflows/ci.yml: pytest, frontend build, and the CLI-as-CI-gate job
   (spec §13) with a committed baseline in examples/.
5. Review docs/progress.md, fix small gaps, and list anything remaining.
6. Run every check. Real output in the PR.
```

---

### Want to try it all in one go?

You can paste all five tasks into one task, but expect a lower-quality result.
Very long tasks tend to skip tests, cut corners in the frontend, and give you
one giant PR you can't review. The five-task route takes about the same total
time and is far more reliable.
