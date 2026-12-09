# From a local check to a CI gate

Run the three services together to explore Drift. Run the CLI alone to give a build server a yes-or-no answer about a particular response.

## Follow the processes

`scripts/dev.py` starts two Uvicorn processes and one Vite process. Each gets its own working directory. The launcher reads their output concurrently and adds a service name so that a frontend build error and an API startup error are distinguishable in one terminal. Ctrl+C signals the supervisor to stop its children.

The CI gate follows a different path. The workflow starts the demo, fetches a real user response to a temporary file and passes it to `backend/app/cli.py`. The CLI calls inference and comparison against `examples/demo-user-baseline.json`. It prints findings and passes the result back to the shell as an exit code.

A committed baseline makes the comparison reproducible. If a future API returns a string age where the reviewed baseline recorded a number, the high gate exits 1. Regenerating the baseline from the new response during that same check would erase the evidence of the change.

## Run and test

After the README's one-time installation, start everything from the repository root.

~~~powershell
.\.venv\Scripts\python scripts/dev.py
~~~

Press Ctrl+C, then run:

~~~powershell
Push-Location backend
..\.venv\Scripts\python -m pytest -q
Pop-Location
npm --prefix frontend run build
~~~

In Bash:

~~~bash
.venv/bin/python scripts/dev.py
# After Ctrl+C:
(cd backend && ../.venv/bin/python -m pytest -q)
npm --prefix frontend run build
~~~

## Troubleshooting

- If a port is busy, read the service prefix to identify the conflict. Stop your earlier launcher or server and try again.
- If Vite is missing, run `npm --prefix frontend ci` from the root to restore the locked packages.
- If the gate reports high drift, inspect the path and category in its table. Review the schema change before updating the committed baseline.

## Self-check

1. Why does each child get its own directory?
2. Why read output from all three services concurrently?
3. What does a high finding do to the high-threshold job?
4. Where does the CI baseline come from?
5. Which check catches TypeScript errors?

## Answers

1. Module imports and relative configuration paths resolve against the service that owns them.
2. Logs stay live and a full output pipe cannot block another service from starting.
3. The CLI exits 1 and the job fails.
4. The repository contains a reviewed schema inferred from three original demo users.
5. The frontend build runs the TypeScript compiler before Vite bundles the app.
