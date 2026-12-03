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
- LangGraph state is checkpointed to SQLite as an audit log (it is not used for resume or memory).

## Status (2026-12-03)
- Done: ingest, retrieval evaluation, verified Q&A pipeline, LangGraph agent with three modes, interactive console,
  cross-reference expansion and explicit article detection, evaluation sets (52 questions, 36 claims, 17 situations,
  18 hard questions), 55 passing tests.
- Hard-set score for `agent-v6` (temperature 0, no test-specific hints): **67/71**, one run. The earlier v5 pair of runs
  (66/71 and 64/71) shows a spread of a few points. Misses: `eval/hard_report.md`, variance: `eval/variance_report.md`.
- Known gaps, with evidence and cheap fixes: `eval/GAPS_AUDIT.md` (verifier limits, small self-labelled eval sets;
  corpus confirmed latest edition).
- Not done: 5-minute talk script, Q&A prep sheet, router accuracy run, held-out and cross-article test sets.
- This is a study project and not legal advice.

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
Set `UNIAGENT_DEVICE=cpu` to run the embedding model on the CPU when the GPU is busy. Article vectors are cached in `.cache/embeddings/`.

Put `GEMINI_API_KEY=...` in a local `.env` file (it is git-ignored and must never be committed).
