# Drift progress

- [x] 1. Setup, health endpoint and schema inference
- [ ] 2. Comparator, compare API, CLI and Compare page
- [ ] 3. Database, baselines, demo API and proxy
- [ ] 4. Remaining pages and end-to-end test
- [ ] 5. Documentation, CI and polish

## Decisions

- Moved the supplied specification into its documented location.
- Root depth is zero. At depth 32 a nonempty container keeps its type and receives a depth_limit_hit flag. Each array contributes its first 50 elements.
- An empty sample list yields a root with zero observations and an empty type map.
- Display Unicode keys using quoted bracket notation. JSON path segments preserve the original characters.
- Frontend files reserve the layout. Its build starts in milestone 2.
- The backend tests passed with one dependency deprecation warning from Starlette's test client referencing an older AnyIO alias.
