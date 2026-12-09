# AGENTS.md — working rules for Codex

This repo is **API Drift Guard** ("Drift"): a local-first tool that learns the
structure of JSON API responses and flags structural changes (drift).

- The full product spec is `docs/spec.md`. **It is the source of truth. Read it
  fully at the start of every task.**
- The task prompts are in `docs/codex-tasks.md`.
- Progress is tracked in `docs/progress.md`. Update it at the end of every task.

## Who this is for

- The owner is a second-year Information Science student. They know basic
  Python, SQL, HTML/CSS and are learning backend, APIs, algorithms and testing.
- They develop on Windows 11 with PowerShell, so give PowerShell commands first
  and bash equivalents after. The project must also run on macOS/Linux.
- Budget is zero. No paid APIs, cloud databases or required accounts.
- The goal is a working portfolio project **that the owner understands**.

## How to work (Codex cloud: one task = one pull request)

1. **Do only the milestone the task asks for.** Don't start later milestones.
   Finish the requested milestone completely rather than half-doing several.
2. **Verify before you finish.** Run `pytest -q` in `backend/` and, once the
   frontend exists, `npm run build` in `frontend/`. Fix failures. In the PR
   description, paste the **real** final output. Never claim a check passed
   unless you ran it in this task.
3. **Teach in writing.** The owner can't ask you questions mid-task, so for each
   milestone write `docs/learning/milestone-N.md` containing:
   - what was built and why, in plain English
   - how data flows through the new code (file → function → file)
   - the key concepts used (e.g. recursion, set difference, upserts,
     hop-by-hop headers), each explained in 2–4 sentences with a tiny example
   - for `core/inference.py` and `core/comparator.py`: a walkthrough of the
     main functions and 3 edge cases to trace by hand, with answers
   - exact commands to run and test it locally on Windows
   - 3 common errors and how to fix them
   - 5 self-check questions, with answers at the bottom
4. **PR description:** a summary, the files changed, the verification output,
   known gaps, and a suggested commit message.
5. **Keep code small and readable.** Functions under ~40 lines where possible.
   Clear names. Comments explain *why*. No microservices, Docker, auth or
   LLM/RAG. Don't add dependencies beyond spec §2 unless one is truly needed;
   if you do, justify it in the PR.
6. **No fakes.** No hardcoded metrics, no simulated findings, no placeholder
   numbers in the UI. Every visible button must work.
7. **Don't hide failures.** Anything incomplete, skipped or flaky goes in
   `docs/progress.md` and the PR description.
8. **When the spec is ambiguous,** pick the simplest reasonable reading, note it
   under "Decisions" in `docs/progress.md`, and move on.

## Commands

Backend (from `backend/`):
```bash
pip install -r requirements-dev.txt
pytest -q
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Demo API (from `demo-api/`): `uvicorn main:app --reload --host 127.0.0.1 --port 8001`

Frontend (from `frontend/`): `npm install` · `npm run dev` · `npm run build`

Everything at once (repo root): `python scripts/dev.py`

## Safety rules (never break these)

- Never persist raw response values, request bodies, auth headers, cookies or
  query strings. Store **structure only**.
- The proxy forwards only to upstreams configured in the database. Never accept
  a target URL from the request.
- Bind servers to `127.0.0.1` by default.
- Escape all user-controlled text in HTML output.
