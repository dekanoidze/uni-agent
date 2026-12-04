# uni-agent

Georgian Constitution assistant for a university AI project. It answers questions, checks claims and
judges situations using only the text of the Constitution, and code verifies that every quote is
verbatim before the user sees it. Built on the course stack (Python, LangGraph, RAG).

## How it works
`guard -> route -> plan -> retrieve -> generate -> verify -> (retry | vote | fallback) -> finish`

- Retrieval: BGE-M3 embeddings, one chunk per article (78), in-memory cosine search.
- Generation: Gemini (`gemini-3.5-flash-lite`) returns JSON: reasoning, a condition checklist, verdict, answer, citations.
  For claims and situations the verdict is computed by code from the checklist (met / not_met / unknown, plus
  pending / exception for claims).
- Verification (no LLM): every cited article must exist and every quote must appear verbatim in it; numbers in the
  answer must come from the cited text or the question; the paragraph number is computed from the quote.
  Failed checks are fed back for up to 2 retries, otherwise the agent refuses.
- Adaptive vote: claim and situation verdicts get a second opinion, and a third only if the first two disagree
  (`UNIAGENT_VOTES`, default 3; set 1 to turn it off, e.g. on the free tier).
- Three modes: `ask`, `claim` (supported / contradicted / conditional / not_addressed),
  `situation` (lawful / unlawful / unclear). The router picks the mode.
- LangGraph state is checkpointed to SQLite as an audit log (it is not used for resume or memory).

## Status (2026-12-04)
- Done: ingest, retrieval evaluation, verified Q&A pipeline, LangGraph agent with three modes, interactive console,
  cross-reference expansion and explicit article detection, router evaluation, evaluation sets (dev: 36 claims,
  17 situations, 18 hard questions; 52 plain questions; held-out: 45 items; fresh frozen set: 40 items), 91 passing tests.
- Current agent `agent-v11.2` with the adaptive vote (no test-specific hints). Scores as ranges over 3 fresh runs
  (cache off), because the same input can get a different answer on another run:

  | Version | Dev (71) | Held-out (45) |
  |---|---|---|
  | v10 | 68-71 | 42-43 |
  | v11.1 + vote | 69-71 | 42-44 |
  | **v11.2 + vote** | **68-71** | **44-45** |

  Both sets have informed design decisions (see `eval/GAPS_AUDIT.md`), so read them as development numbers.
- **Fresh frozen set (the unbiased number): 37/40** (95% interval 0.80 to 0.97): claims 14/16, situations 12/12,
  questions 11/12; every quote verified, no fallback refusals. The 40 items come from 21 articles no other set uses;
  they were committed and pushed before any run, and run once on the frozen agent (pushed first as `4237828`).
  Report: `eval/fresh_report.md`. Misses: fc03 and fq11 (retrieval did not bring Article 3, so the agent said the
  articles do not cover it; it did not invent an answer), fc06 (answer states the condition but labels the claim
  "supported" instead of "conditional").
  Noise reports: `eval/variance_*.md`; per-run files: `eval/runs/`.
- Plain questions through the agent: 52/52 on `agent-v10` (`eval/questions_report.md`; ask mode has not changed
  since). Router: dev 71/71, held-out 44/45.
- Why retrieval and the verifier: the same model answering from memory cited the right article for 12 of 32 answerable
  questions and none with a verbatim quote (28 answers contained invented quotes); the agent: 32 of 32
  (`eval/baseline_report.md`).
- Retrieval: whole articles (78 chunks) with dense search only. Smaller chunks gave the same recall and accuracy
  (`eval/chunk_ablation_report.md`); adding keyword search gave no gain on dev and held-out (`eval/hybrid_ablation_report.md`).
- Known gaps and limitations, with evidence: `eval/GAPS_AUDIT.md`.
- Not done: 5-minute talk script, Q&A prep sheet.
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
.\.venv\Scripts\python.exe -m uniagent.run_hard_eval [--heldout | --questions | --fresh] [--tag NAME]
```
Evaluation settings: `UNIAGENT_NO_CACHE=1` forces fresh model calls (noise runs), `UNIAGENT_MIN_INTERVAL` sets the pause
between calls (default 6.5 s for the free tier; 0.5 on a paid key), `UNIAGENT_VOTES` sets the vote (1 = off). Without
`--tag`, a run refuses to replace an official report that was made with different settings.
Answers are cached in `.cache/agent/` under a hash of the exact prompt, so editing a prompt never serves an old answer.
Set `UNIAGENT_DEVICE=cpu` to run the embedding model on the CPU when the GPU is busy. Article vectors are cached in `.cache/embeddings/`.

Put `GEMINI_API_KEY=...` in a local `.env` file (it is git-ignored and must never be committed).
