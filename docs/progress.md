# Drift progress

- [x] 1. Setup, health endpoint and schema inference
- [x] 2. Comparator, compare API, CLI and Compare page
- [x] 3. Database, baselines, demo API and proxy
- [x] 4. Remaining pages and end-to-end test
- [x] 5. Documentation, CI and polish

## Decisions

- Moved the supplied specification into its documented location.
- Root depth is zero. At depth 32 a nonempty container keeps its type and receives a depth_limit_hit flag. Each array contributes its first 50 elements.
- An empty sample list yields a root with zero observations and an empty type map.
- Display Unicode keys using quoted bracket notation. JSON path segments preserve the original characters.
- The backend tests passed with one dependency deprecation warning from Starlette's test client referencing an older AnyIO alias.
- Compare treats an outer list as a sample batch. Use an extra pair of brackets for one root-array document. Empty batches receive HTTP 422.
- A single same-type missing/added sibling pair gets a rename suggestion alongside the original findings. Fingerprints use a canonical JSON array of the four identity fields.
- Compare returns both inferred schemas for rendering the trees.
- Milestone 3 uses DRIFT_DB_PATH (default drift.db in the working directory). The API accepts a JSON value in the manual observation body field. Invalid response JSON is counted per running instance. Durable aggregates come from SQLite.
- SQLite reserves the writer before candidate merges and approvals. On supersession, open findings become resolved; acknowledged findings retain their review history.
- Proxy analysis uses a 5 MiB decoded-body cap. Responses are buffered; streaming, SSE, WebSockets and HTTP/2 push are unsupported. Per-request overhead is logged. The <10 ms target has no performance certification.
- Verified the proxy-to-demo workflow with two live local servers, plus the backend suite and frontend production build. The test client still emits its existing AnyIO deprecation warning.
- Playground uses the configured demo project's URL for scenario changes. A repeat run trains a new candidate when the variant already has an active baseline and no candidate. Restore resets the demo scenario while preserving review history.
- Verified the two-server HTTP test and exercised the six-step flow, export, review filters and actions, and endpoint approval in Chromium on Linux. The existing test-client warning remains. Windows commands are documented and were not executed here.

## Milestone 5 verification and remaining work

- The launcher starts all three services and prefixes their output. Linux checks verified real HTTP responses, Ctrl+C signal handling and release of all three ports using alternate local ports. Native Windows shutdown remains unverified.
- The CLI gate checks a live original demo user against a committed three-sample baseline. A separate negative check switched the demo to type_change and verified exit 1 at age.
- The README uses an explicitly illustrative Blush vignette pending the owner's firsthand account. The screenshot placeholders await captures. The small-response proxy performance target remains unbenchmarked. Optional stretch features are listed in the README roadmap.
