# Learning Drift’s schema tree

A JSON response is one observation. Drift keeps field names, types and counts so that two responses with different prices can still describe the same structure. The health route in backend/app/main.py lets you check that the server is running.

## Follow one value

The tests in backend/tests/test_foundation.py pass Python values directly to core/inference.py. The health route handles a separate request. A later milestone will connect inference to HTTP.

Start with infer({"orders":[{"id":7},{}]}). A recursive call answers the same question for a smaller value. Each call owns one node and returns its finished answer to its caller.

1. The root is one object. To fill its properties, the root calls the helper on the value of orders at depth 1 and waits for the returned node.
2. That value is one array. The array calls the helper on its first element, an object at depth 2. The object calls it again on 7 at depth 3.
3. The number is a base case. It immediately returns a node with seen equal to 1 and one number observation. The waiting object puts that node under id. The array takes the completed object as its first items summary.
4. The second element is an empty object. It returns one object observation with an empty properties map. The array merges this with its first summary. The returned items node now has two object observations and one observation of id.
5. The array returns to the root, which puts the array node under orders. The array itself was seen once, its elements twice. The call stack follows nesting downward and carries summaries upward.

## How merge walks two trees

Imagine merging {"user":{"age":8}} with {"user":{"age":null,"name":"Jo"}} after calling infer on each. At the root, merge adds seen and the type counts. Both roots have user, so it pauses construction of the root and calls merge on the two user nodes.

At user, the union of keys is age and name. Both sides have age. That recursive call adds the two leaf counters and returns seen 2 with one number and one null. Only one side has name, so the helper copies that subtree. Its seen stays 1. The user call returns its completed children, then the root attaches user and returns. Arrays follow the same process with a single shared items position. An empty array supplies no items evidence.

Associativity means regrouping batches gives the same result. For example, counting three occurrences as (1+1)+1 gives the same total as 1+(1+1). Merge applies that addition independently at every matching position.

infer_many folds documents into an initially empty root and records the number of documents beside it. schema_hash projects the finished tree onto type names, keys and element shapes, sorts it and hashes the encoding. Changing 8 to 9 leaves that encoding identical.

A path identifies a position across documents. core/paths.py uses a distinct ITEMS marker for array elements, so a literal key named [] survives a JSON round trip.

## Trace these by hand

1. Merge {}, {"x":null} and {"x":false}. Answer: x was seen twice among three objects, once null and once boolean.
2. Merge [] and [1,2.5]. Answer: two arrays, one empty, two number elements. The empty array adds zero elements.
3. Merge {"p":null} and {"p":{"x":1}}. Answer: x appeared in the only object at p, giving presence 1/1 even though there were two documents.

## Run locally

From the repository root, with Python 3.11 or newer, in PowerShell:

~~~powershell
py -m venv .venv
cd backend
..\.venv\Scripts\python -m pip install -r requirements-dev.txt
..\.venv\Scripts\python -m pytest -q
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

In another PowerShell window run `Invoke-RestMethod http://127.0.0.1:8000/api/health`. Expect status ok and application Drift.

In Bash:

~~~bash
python3 -m venv .venv
cd backend
../.venv/bin/python -m pip install -r requirements-dev.txt
../.venv/bin/python -m pytest -q
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

From another terminal run `curl http://127.0.0.1:8000/api/health`.

## Troubleshooting

- “No module named app” means the import path may be wrong. Start Uvicorn inside backend.
- “No module named pytest” means the running interpreter needs the development requirements. Use the same virtual environment for installation and testing.
- “Address already in use” means another process holds port 8000. Choose port 8010 in both the launch command and the health request.

## Self-check

1. Where does recursion stop for a string?
2. What does seen count when a key is absent?
3. Which denominator measures a nested property’s presence?
4. How does an empty array affect its element schema?
5. Why sort keys before hashing?

## Answers

1. At the string itself. It returns a leaf immediately.
2. That document adds zero to the child’s seen count.
3. The number of object observations at its immediate parent.
4. It contributes no elements and increments the empty-array counter.
5. Different insertion orders should produce identical bytes for the same shape.
