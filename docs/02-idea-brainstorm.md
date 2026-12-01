# Phase 2: Idea brainstorm (open, not yet frozen)

Candidates still alive: **A** tournament director agent, **B** Georgian-language legal assistant.

## Facts that affect the choice

- Your machine: 16 GB RAM, RTX 3050 Ti laptop GPU (about 4 GB VRAM). Local models are limited to small ones (about 3B to 4B). Georgian quality on such models is very likely poor, so B needs a hosted model. A works with local or hosted models.
- Python, `uv` and Ollama are not installed yet.
- No API keys yet. Candidate free option: a Gemini API key from Google AI Studio (the course uses one for ADK).
- BoardGameGeek API: anonymous calls return 401. A registered app token is required and approval may take a week or more. Do not depend on it. Use rulebook PDFs you upload and a hand-curated game list.
- Matsne (Georgian laws): public law pages load. `robots.txt` sets a 10 s crawl delay and disallows `/search`. The `/opendata` page returned "Access Denied". Plan for a curated set of 5 to 8 laws, not a full mirror.
- `BGC-v0.2.md` is your own bachelor project with two friends. Check with your lecturer that reusing its domain for this agent project is allowed, and keep the agent a separate deliverable that only talks to the BGC data model.

## A: Tournament director agent

- Deterministic scoring engine (placement points, `T x 0.8^(P-1)`, tie-breaks) in unit-tested Python; the LLM only calls it as a tool.
- Free-text result intake: "Nika won, Ana second, Luka third on table 2" becomes validated data.
- Rules assistant: RAG over uploaded rulebook PDFs with page citations.
- Supervisor plans stage transitions and tables; anomalies are flagged.
- LangGraph `interrupt` for disputed results (matches "admin resolves dispute" in your spec).
- Scope: one vertical slice (league stage plus knockout, two scoring policies).
- Evaluation: extraction accuracy, scoring unit tests against the spec's example distributions, rules-answer citation accuracy.
- Main risk: sounding like "CRUD plus LLM". Counter by demoing planning, tool use and the human gate.

## B: Georgian legal assistant

- Chunk by article (მუხლი), so every answer cites an article and citations can be checked automatically.
- Router picks the law, then retrieve and rerank, draft, then a verifier checks each claim against the cited text.
- Deterministic tools for deadlines and notice periods; guardrail callback for disclaimer and scope.
- Evaluation: does the cited article contain the answer; answer accuracy on a Georgian question set.
- Main risks: unverified Georgian model quality, amended laws (use the current consolidated version and show its date), live trap questions from the jury.

## Decision spikes (about one day each)

- **B spike:** ingest 2 laws by article, ask 15 Georgian questions across 2 to 3 hosted models. Drop B if fewer than about 12 answers cite the right article.
- **A spike:** build the scoring engine and free-text result intake; check against the spec's example distributions (`[1, 0.33, 0]`, `[1, 0.5, 0.25, 0]`, and so on).

Current lean: B if its spike passes (more unusual, clear social value); A as the reliable fallback, and stronger now that BGC is your own project.

## Open items

1. Pick the idea after the spikes.
2. Get at least one API key (Gemini AI Studio free tier is the easiest start).
3. Install Python 3.11+ and create a virtual environment.
4. Send the remaining grading rubric items (only the 5 min presentation and 10 min questions line is known).
