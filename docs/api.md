# HTTP reference

Drift listens on http://127.0.0.1:8000. Its live OpenAPI document is at `/openapi.json` and its interactive reference at `/docs`. Send request bodies as application/json. The JSON input routes limit requests to 2 MiB. The supported browser origins are localhost and 127.0.0.1 on port 5173.

## Stateless operations

| Method and path | Request and result |
|---|---|
| GET /api/health | Returns `{"status":"ok","application":"Drift"}`. |
| POST /api/infer | Send `{"samples":[{"age":21},{"age":22}]}`. Returns samples and a root schema node with type and presence counts. |
| POST /api/compare | Send `{"before":{"age":21},"after":{"age":"21"}}`. Returns status, counts by severity, findings, and both inferred schemas. A list on either side is a batch. Wrap a root array in an extra list. |

## Monitoring and review

IDs in these routes are integer database IDs. The proxy uses the project slug. Successful reads and updates return HTTP 200 unless marked otherwise.

| Method and path | Input or filter | Result |
|---|---|---|
| GET /api/projects | — | Projects in ID order, including demo |
| POST /api/projects | `{"name":"shop","upstream_base_url":"http://127.0.0.1:9000"}` | Created project (201). Use a unique lowercase slug and an HTTP(S) base URL without credentials, query or fragment. |
| POST /api/projects/{id}/routes | `{"method":"GET","template":"/orders/{id}"}` | Created template (201) |
| POST /api/observations | `{"project_id":1,"method":"GET","path":"/users/1","status_code":200,"media_type":"application/json","body":{"age":21}}` | Variant ID and finding count, or a skip reason. Use the actual project ID from the list. |
| GET /api/variants | Optional project_id | Variant summaries with observation count, baseline version and open finding count |
| GET /api/variants/{id} | — | Variant, active and candidate rows when present, field presence |
| POST /api/variants/{id}/candidate | No body | Empty candidate (201) |
| DELETE /api/variants/{id}/candidate | No body | Discarded candidate ID |
| POST /api/baselines/{id}/approve | No body | Promoted nonempty candidate |
| GET /api/variants/{id}/baselines | — | Version history, newest first |
| GET /api/baselines/{a}/diff/{b} | Two baseline IDs belonging to one variant | Comparison report from a to b |
| GET /api/findings | Optional variant_id, severity, status | Matching findings, latest observation first. Severity is info, low, medium or high. |
| PATCH /api/findings/{id} | `{"review_status":"acknowledged"}` | Updated finding. Allowed statuses are open, acknowledged and resolved. |
| GET /api/dashboard | — | Variant and observation totals, endpoints with open drift, open high findings, pending candidates, last observation timestamp and process-local invalid_json count |
| GET /api/variants/{id}/report | Optional format=json | Object containing variant detail and its findings |

## Forwarding

`/proxy/{project}/{path}` accepts GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS and TRACE. For example, GET /proxy/demo/users/1 sends GET /users/1 to the demo project's configured upstream. Query parameters are forwarded. The client receives the upstream status and response body, subject to HTTP decoding and header handling. Unknown projects return 404. Upstream connection or timeout errors return 502.

Drift application errors use `{"error":{"code":"…","message":"…"}}`. Common statuses include 409 for duplicate projects or invalid approval transitions, 413 for oversized JSON requests and 422 for invalid inputs. Upstream responses keep their own error format.

## Demo API

The separate demo listens on http://127.0.0.1:8001. GET /users/{id}, GET /products/{id} and GET /orders/{id} accept integer IDs and generate fictional responses. GET /scenario returns the current name. POST /scenario with `{"name":"type_change"}` sets the shared scenario and returns its name.

Available names are original, missing_field, added_field, type_change, null_value, renamed_field, nested_change, array_item_change and object_to_array. Set original to restore the normal shape. Previously recorded Drift observations remain available.
