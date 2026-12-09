# Comparing two response shapes

Drift now answers “which assumption about my JSON changed?” Load the Users example and compare. The age field changed from a number to a string. That matters to code adding one to an age because JavaScript evaluates `"20" + 1` as `"201"`.

## Follow a comparison

App.tsx parses the editors. api/client.ts posts the samples to routes/compare.py, where infer_many builds one tree per side. core/comparator.py walks those trees and returns findings with paths, evidence and suggestions. App.tsx uses the same structured paths to highlight the two trees. The CLI reads files and calls the same Python core directly.

### The parallel walk

Think of two bookmarks, one in each tree. Both start at the root. When both roots contain objects, properties() compares their child keys. For a shared user key, walk() moves both bookmarks down to user. For a shared age key it does the same again, carrying the path (user, age). Now it can compare the types at user.age without mixing them with types at user.name.

At user.age, the old non-null type set is {number} and the new set is {string}. Their intersection is empty. emit() records a high type_changed finding and walk() returns to user so another sibling can be checked. If the change had been at user itself, from object to array, descending into age would count the same structural replacement twice. That branch ends at user.

For arrays the two bookmarks descend through the ITEMS marker to the summaries of all observed elements. They never pair individual elements by index. An empty current array has no element summary, so it provides no evidence that an item's price disappeared.

### Set difference and presence

Suppose old keys are {id, age, phone} and new keys are {id, age, active}. Subtracting new from old leaves {phone}, the missing keys. Reversing the subtraction gives {active}, the added keys. Intersection gives {id, age}, the keys where both bookmarks can continue.

Presence determines how to label a missing key. If phone appeared in two of three baseline user objects, its absence is informational. Only object observations at user count toward that denominator. A third document with user set to null cannot tell us whether a user object has a phone property.

Fingerprinting serializes the path segments, category and sorted type lists, then hashes those bytes. A second number-to-string change at user.age gets the same identifier even if the values or sample count differ. Confidence separately records how much evidence the baseline contains.

## Three hand traces

1. A boolean becomes null. Removing null leaves an empty current non-null set, so there are no competing non-null types. The new null produces one medium null_introduced finding.
2. Before has user.address.city and after has no user. The missing key set at the root contains user. If it appeared in every baseline object, the result is one high field_missing at user.
3. Before has surname, after has familyName, and both are strings. The only missing and added sibling keys have identical type sets. Drift reports both observations and an informational possible_rename suggestion. A human decides whether the names refer to the same thing.

## Run locally

From the repository root in PowerShell:

~~~powershell
py -m venv .venv
cd backend
..\.venv\Scripts\python -m pip install -r requirements-dev.txt
..\.venv\Scripts\python -m pytest -q
..\.venv\Scripts\python -m app.cli infer "../examples/users/*.json" -o "$env:TEMP/drift-baseline.json"
..\.venv\Scripts\python -m app.cli check "$env:TEMP/drift-baseline.json" ../examples/changed-user.json --fail-on high
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

In Bash:

~~~bash
python3 -m venv .venv
cd backend
../.venv/bin/python -m pip install -r requirements-dev.txt
../.venv/bin/python -m pytest -q
../.venv/bin/python -m app.cli infer '../examples/users/*.json' -o /tmp/drift-baseline.json
../.venv/bin/python -m app.cli check /tmp/drift-baseline.json ../examples/changed-user.json --fail-on high
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

In either shell open a second terminal at the repo root and run:

~~~sh
cd frontend
npm ci
npm run build
npm run dev
~~~

Open the printed local address, select Users, then Compare. The CLI example exits with 1 because age crossed the selected threshold.

## Troubleshooting

- Failed to fetch: start the backend. If it uses a different port, set VITE_API_URL in frontend/.env and restart Vite.
- Invalid JSON: use double quotes around keys and remove trailing commas.
- Unexpected root-array comparison: the outer list groups samples. To compare a single empty array with a single populated array, enter [[]] and [[1]].

## Self-check

1. Which set operation finds new fields?
2. Where does traversal stop for an object replaced by an array?
3. What evidence does an empty array give for an element type?
4. When is confidence low?
5. Does a medium finding fail a high-only CLI gate?

## Answers

1. Current keys minus baseline keys.
2. At the replaced container.
3. None.
4. With fewer than three baseline documents.
5. No. The gate fails for findings at or above its threshold.
