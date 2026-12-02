# uni-agent

Georgian Constitution assistant for a university AI project. It answers questions, checks claims and
judges situations using only the text of the Constitution, and code verifies that every quote is
verbatim before the user sees it. Built on the course stack (Python, LangGraph, RAG).

## How it works
`guard -> route -> plan -> retrieve -> generate -> verify -> (retry | fallback | finish)`

- Retrieval: BGE-M3 embeddings, one chunk per article (78), in-memory cosine search.
- Generation: Gemini (free tier) returns JSON: verdict, answer, citations.
- Verification (no LLM): every cited article must exist and every quote must appear verbatim in it.
  Failed checks are fed back for up to 2 retries, otherwise the agent refuses.
- Three modes: `ask`, `claim` (supported / contradicted / conditional / not_addressed),
  `situation` (lawful / unlawful / unclear). The router picks the mode.
- LangGraph state is checkpointed to SQLite.

## Status (end of day 1, 2026-12-01)
- Done: ingest, retrieval evaluation, verified Q&A pipeline, LangGraph agent with three modes,
  evaluation sets (52 questions, 36 claims, 17 situations, 18 hard questions), tests (36 passing).
- Results: see `eval/*_report.md`. Hard sets: 66/71 (agent-v2).
- Known caveat: the agent-v3 prompt contains hints written for specific hard-set items. Do not
  report its 5/5 spot check as a general result.
- Not done: demo UI, 5-minute talk script, Q&A prep sheet, router accuracy run, held-out test set.

## Run
Interactive menu (pick a mode, then type your text): double-click `run.bat`, or in PowerShell:
```powershell
$env:PYTHONPATH="src"; $env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\python.exe -m uniagent.cli
```

Other commands:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uniagent.agent "საქართველოს პარლამენტი ორპალატიანია." --mode claim
.\.venv\Scripts\python.exe -m uniagent.run_hard_eval
```
Put `GEMINI_API_KEY=...` in a local `.env` file (it is git-ignored and must never be committed).
