# How Drift follows a response

## Three local processes

The launcher starts Uvicorn in backend/ and demo-api/, plus Vite in frontend/. Each service has its own working directory and log prefix. The backend owns the SQLite engine and a shared HTTPX client for its lifespan. At startup it ensures the demo project and its three GET route templates exist. The demo owns the in-memory scenario. Playground calls its scenario endpoint directly, then sends user requests through Drift to create observations.

## Two paths through the core

Compare and the CLI call the same pure Python inference and comparison functions. A node counts observed types and field occurrences. Presence divides a child's seen count by its parent's object count. Array elements share an items node, so a change at orders[].price has a stable position across different array lengths. The comparator walks matching paths, emits a finding when a rule matches, and stops descending when a parent replacement explains the change.

The proxy obtains the upstream authority from the project row. It forwards the request, filters connection-specific headers and returns the upstream result, including redirects. HTTPX decodes compressed bodies, so Drift rebuilds response length and removes the upstream encoding header. The 10-second timeout and 5 MiB decoded analysis cap apply here. An analysis failure is logged separately so the client can still receive the upstream response.

## What a transaction records

1. Ingest accepts JSON media types and resolves a method and literal path against the project's registered templates. The fallback is the literal path without the query.
2. The variant key combines project, method, route, HTTP status and media type. A shape hash groups repeated observations within that variant. Counts and timestamps track recurrence.
3. The first observation creates candidate v1. Further observations merge into its schema. Approval freezes the reviewed shape. A later candidate trains alongside the active version; approving it supersedes the old version and resolves that version's open findings.
4. Comparison against an active version upserts findings by baseline ID and fingerprint. Review status is independent of occurrence count. Routes expose current baselines, history, version diffs and JSON reports.

SQLite serializes the read/merge/write sequence with an immediate write transaction. Unique constraints enforce observation, variant and finding identities, and a partial index limits each variant to one active and one candidate baseline. The database retains structure and review metadata. Body values, headers, cookies and query strings are excluded.

## Reading the results

The React client reads dashboard totals and polls endpoint and finding resources after three seconds. Changing filters cancels stale reads. Approval and review actions write through the backend, then refresh the view. The CLI runs independently of these services: it reads document files, builds a structural baseline or compares one response, and returns the selected threshold as a process exit status.

[HTTP operations](api.md) · [Milestone walkthroughs](learning/milestone-4.md)
