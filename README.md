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
- Current agent `agent-v10` (condition checklist with a code-computed verdict and a `pending` status for transitional
  provisions, quote repair, thinking level medium; no test-specific hints). Hard (dev) set: **70/71** (95% interval
  0.92 to 1.00); v9 67/71, v7 67/71. The dev set is contaminated (c29 and c30 were used to design the `pending` rule),
  so do not read it as a generalization score. Scores differ by a few items between runs (v5: 66/71 and 64/71).
  Misses: `eval/hard_report.md`.
- Held-out set (frozen before the first run, never tuned on): v7 **41/45**, v9 **43/45**, v10 **43/45** (95% interval
  0.85 to 0.99). Paired exact test v9 vs v7: p = 0.63, so an improvement is likely but not proven; v10 changed nothing
  on held-out. Remaining misses are two conditional claims. Report: `eval/heldout_report.md`; saved runs for paired
  comparison: `eval/baselines/`.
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
