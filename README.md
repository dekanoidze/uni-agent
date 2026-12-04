# uni-agent

Georgian Constitution assistant for a university AI project. It answers questions, checks claims and judges
situations using only the text of the Constitution, and code verifies every quote before the user sees it.
Built with Python, LangGraph and RAG. This is a study project and not legal advice.

## How it works
`guard -> route -> plan -> retrieve -> generate -> verify -> (retry | vote | fallback) -> finish`

- **Modes**: `ask` (answer a question), `claim` (supported / contradicted / conditional / not_addressed) and
  `situation` (lawful / unlawful / unclear). The user picks the mode in the menu, or a router model picks it.
- **Guard**: empty input and input over 1,500 characters are refused without a model call.
- **Plan**: for claims and situations the model names 2-3 constitutional topics to search for.
- **Retrieve**: BGE-M3 embeddings over the 78 articles (one chunk per article). The context is the top 5 articles,
  plus articles the user names ("მუხლი 13"), the planned topics and articles cited by the top results, at most 8.
- **Generate**: Gemini (`gemini-3.5-flash-lite`, temperature 0) returns JSON: reasoning, a checklist of the
  article's conditions, verdict, answer and quotes. For claims and situations, code computes the verdict from the
  checklist (met / not_met / unknown, plus pending / exception for claims).
- **Verify** (code, no model): every cited article must exist and every quote must appear in it word for word; a
  near-miss copy is repaired only if numbers and negations stay the same. Numbers in the answer must come from the
  cited articles or the question, and the paragraph number is computed from the quote. A failed check is sent back to the
  model (up to 2 retries); if it still fails, the agent refuses instead of showing an unverified answer.
- **Vote**: a claim or situation verdict gets a second opinion, and a third only if the first two disagree.
  Only opinions that pass verification count.
- Every run's state is stored in SQLite (`.cache/agent_checkpoints.sqlite`) as an audit log.

## Results
Scores are ranges over 3 runs, because the same input can get a different answer on another run. The final agent
is `agent-v11.2` with the vote:

| Version | Dev (71 items) | Held-out (45 items) |
|---|---|---|
| v10 | 68-71 | 42-43 |
| v11.1 + vote | 69-71 | 42-44 |
| **v11.2 + vote (final)** | **68-71** | **44-45** |

- **Fresh set: 37/40** (95% interval 0.80 to 0.97), the unbiased number. 40 items written from 21 articles that no
  other set uses, pushed before any run and run once on the frozen agent. Misses: fc03 and fq11 (Article 3 was not
  retrieved, so the agent said the articles do not cover it instead of inventing an answer) and fc06 (labelled
  "supported" instead of "conditional"). Report: `eval/fresh_report.md`.
- Dev and held-out informed design decisions, so read them as development numbers (`eval/variance_*.md`).
- Plain questions: 52/52 on `agent-v10`; ask mode has not changed since (`eval/questions_report.md`). Router: dev 71/71, held-out 44/45 (`eval/router_*report.md`).
- **Why retrieval and the verifier**: the same model answering from memory cited the right article for 12 of 32
  questions, and 28 answers contained invented quotes; the agent cited the right article with verified quotes for
  32 of 32 (`eval/baseline_report.md`).
- **Retrieval choices**: BGE-M3 beat multilingual-e5 (recall@1 0.97 vs 0.84, `eval/retrieval_report.md`). Smaller
  chunks (`eval/chunk_ablation_report.md`) and added keyword search (`eval/hybrid_ablation_report.md`) gave no gain.
- Known gaps and limitations, with evidence: `eval/GAPS_AUDIT.md`.

## Run
Put `GEMINI_API_KEY=...` in a local `.env` file (git-ignored; never commit it). Then double-click `run.bat`: it opens a local page at `http://127.0.0.1:8765` (reachable only from this computer).
Pick a mode, type the text, and tick "Show step trace" to see each step. The same agent also runs in the console
(the Windows console font has no Georgian letters, so text there can overlap):
```powershell
$env:PYTHONPATH="src"; $env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\python.exe -m uniagent.web     # browser page (what run.bat does)
.\.venv\Scripts\python.exe -m uniagent.cli     # console menu; `t` shows the step trace
```
One-off from the command line:
`python -m uniagent.agent "საქართველოს პარლამენტი ორპალატიანია." --mode claim`.
On the free tier set `UNIAGENT_VOTES=1` (no vote) to stay within the request limit.

## Reproduce the evaluation
```powershell
.\.venv\Scripts\python.exe -m pytest -q                       # 93 tests, no API calls
.\.venv\Scripts\python.exe -m uniagent.run_hard_eval [--heldout | --fresh | --questions] [--tag NAME]
```
Scoring is done by code, not by a model. `UNIAGENT_NO_CACHE=1` forces fresh model calls (needed for the noise runs)
and `UNIAGENT_MIN_INTERVAL=0.5` shortens the pause between calls on a paid key (default 6.5 s for the free tier).
`--tag` writes to `eval/runs/`; without it, a run refuses to replace a report made with different settings.
