# Phase 1: Agent research

Sources studied: the `msitarzewski/agency-agents` repo (also cloned locally at `~/Projects/agency-agents`), the READMEs of five open-source frameworks, and the course repo `higgs-labs/ai-llm-course`.

Important framing for the Q&A: none of these agents are trained. They are built from prompts, tools, orchestration, memory and evaluation. Fine-tuning appears in the course only as LoRA (`peft` in `requirements.txt`).

## A. agency-agents (role-based persona collection)

What it is: about 170k stars, markdown files grouped by division (engineering, testing, security, ...). Installed into Claude Code, Cursor, Aider and others by `scripts/install.sh` (one `install_<tool>` function per tool). `strategy/runbooks.json` lists which agents form a team per scenario; `divisions.json` lists the divisions.

Shared file structure of every agent: front matter (`name`, `description`, `emoji`, `vibe`), then Identity and Memory, Core Mission, Critical Rules, Deliverables (with code or templates), Workflow, Communication Style, Success Metrics.

Agents read (one-page summaries):

- **Code Reviewer** (76 lines). Single agent, no tools. Rules are concrete: be specific, explain why, prioritise with three severity markers (blocker, suggestion, nit), praise good code. Fixed comment format. Takeaway: a strict output format plus severity levels makes output predictable.
- **Agents Orchestrator** (367 lines). Pipeline manager: PM, architecture, then a dev and QA loop per task, then integration. Rules: maximum 3 retries per task, then escalate; no advancing without a QA PASS; defaults to FAIL on inconclusive evidence. Takeaway: evaluator-optimizer loop with a hard retry cap and an escalation path.
- **Reality Checker** (249 lines). Final gate. Defaults to "NEEDS WORK", treats perfect scores from earlier agents as a red flag, requires evidence files, lists automatic-fail triggers. Takeaway: verifier agents should be sceptical by default and judge evidence, not claims.
- **Evidence Collector** (210 lines). QA agent that must produce screenshots and a `test-results.json`; "zero issues" is a warning sign. Takeaway: force the verifier to produce checkable artefacts.
- **Multi-Agent Systems Architect** (600 lines). Covers five topologies (sequential, parallel fan-out and fan-in, hierarchical, evaluator-optimizer, mesh), context budgeting, a failure taxonomy, circuit breakers, least privilege, human-in-the-loop gates, trace IDs, and "no deployment without evals (at least 20 cases)". Takeaway: this is the best checklist to reuse for our design and our Q&A answers. Default to hierarchical, not mesh.
- **Prompt Engineer** (209 lines). Prompt regression test suites at temperature 0, record model, version and settings, re-run all earlier cases after each change. Takeaway: treat prompts like code with tests.
- **Workflow Architect** (597 lines). Writes a workflow tree spec: every step, every branch, failure states, handoff contracts, cleanup inventory, test cases. Takeaway: spec the failure paths before coding.
- **Security Architect** (307 lines). Threat model with trust boundaries, STRIDE; an AI/LLM section on prompt injection, output validation, PII redaction, rate limits. Takeaway: add a short threat model for the agent.
- **Clinical Evidence Agent** (231 lines). Every claim is sourced or flagged; separates validated from directional claims; never claims diagnostic authority. Takeaway: the same pattern fits any "high-stakes advice" agent (citations, labelled uncertainty, no authority claims).
- **Handoff templates** (`strategy/coordination`). Standard formats for handoff, QA PASS, QA FAIL with retry instructions, escalation report, phase gate. Takeaway: structured, typed messages between agents.
- **Workflow with memory** (`examples`). Replaces copy-paste handoffs with `remember` and `recall` on an MCP memory server, with rollback. Takeaway: shared memory plus checkpoints.

Weak points to avoid: personas are plain prompts with no automated tests in the repo for agent behaviour; the large role list invites over-splitting into too many agents.

## B. Open-source frameworks (from their READMEs)

| Project | Architecture | State / memory | Human-in-the-loop | Evaluation / debugging | Note |
| --- | --- | --- | --- | --- | --- |
| LangGraph (about 45k stars, MIT) | Low-level graph of nodes and edges, durable execution | Short-term state plus long-term memory, checkpointers | Interrupts that inspect and edit state | LangSmith traces | Used in the course; best fit for us |
| Google ADK 2.0 (Apache 2.0) | `Agent` plus graph-based `Workflow`, multi-agent hierarchies, Task API | Sessions and state | Tool confirmation flow | Built-in `adk eval` with eval sets, `adk web` dev UI | Used in the course lesson 12 |
| OpenHands (Agent Canvas) | Agent Server (REST API) plus Automation Server, agents in Docker sandboxes | Conversations stored per server | Runs on schedules or webhooks | Per-conversation isolation | Lesson: sandbox risky tools |
| CrewAI | Crews (role-based autonomy) plus Flows (event-driven, state, routing) | Memory, knowledge, checkpointing | Human review supported | Telemetry, control plane | Lesson: combine autonomy with explicit control |
| AutoGen (Microsoft) | Conversable agents, group chats | Per-agent | Yes | AutoGen Studio | Archived and unmaintained; successor is Microsoft Agent Framework. Do not build on it |
| Aider | Single terminal pair-programming agent | Repo map of the codebase, git history | You review diffs | Lint and test after every change; public leaderboards | Lesson: give the model a compact map of its data, verify with real tests |

## C. Course baseline (what we already know how to build)

Lesson to file map: 3 `ctx_memory.py` (conversation memory), 4 `chatbot_logging.py` (logging), 5 and 7 (Chroma vector DB, simple RAG), 6 `function-calling.py` (tool calling with Ollama), 8 LangChain, 9 `query_expander_final.py` and `reranking_cohere.py` (multi-query expansion, Cohere `rerank-v3.5`), 10 LangGraph (`9_self_correcting_code.py` loop, `11_interrupt_for_approval.py` pause and resume with `update_state`, `14_sqlite_persistence.py` durable `SqliteSaver`), 11 MultiAgent (`4_supervisor_agent.py` structured routing with `Literal` and `with_structured_output`, `13_hierarchical_routing.py`, `15_multi_agent_research_system.py` with a `Send` fan-out, analyst, writer and a quality gate loop), 12 ADK (`SequentialAgent`, `ParallelAgent`, sessions, `before_model_callback` guardrail).

## D. Comparison matrix

Columns: A = agency-agents, LG = LangGraph, ADK, OH = OpenHands, CR = CrewAI, AI = Aider, Course.

| Technique | A | LG | ADK | OH | CR | AI | Course |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Role-specific prompt with strict output format | yes | - | yes | - | yes | - | yes |
| Supervisor / hierarchical routing | yes | yes | yes | - | yes | - | yes |
| Evaluator loop with retry cap | yes | yes | yes | - | - | yes (lint/test) | yes |
| Durable state / checkpoints | memory server | yes | sessions | server | yes | git | yes |
| Human approval gate | escalation reports | interrupts | tool confirmation | - | yes | diff review | yes |
| Guardrails / callbacks | rules in prompt | - | callbacks | sandbox | guardrails | - | yes |
| RAG / compact data map | - | - | tools | - | knowledge | repo map | yes |
| Built-in evals | prompt tests (advice) | LangSmith | `adk eval` | - | - | leaderboards | - |
| Observability / traces | trace_id (advice) | LangSmith | dev UI | run history | telemetry | - | logging |

Gap in the course: evaluation. This is where we can stand out.

## E. Best practices we adopt (8)

1. **Deterministic core, LLM at the edges.** Anything that must be exact (scores, deadlines, calculations) lives in tested code the agent calls as a tool. (Aider tests, Architect "contracts not prose".)
2. **Hierarchical supervisor with structured routing**, not a mesh. Use `Literal` schemas so routing cannot break. (Architect, course lesson 11.)
3. **Sceptical verifier that checks evidence**, defaulting to reject, with a hard retry cap of 3 and an escalation path. (Reality Checker, Orchestrator.)
4. **Every claim sourced or flagged.** Citations are checked against the retrieved text. (Clinical Evidence Agent.)
5. **Human approval gate** at the one high-impact decision, using LangGraph `interrupt_before` and `SqliteSaver`. (Course lesson 10.)
6. **Eval suite before shipping**: at least 20 cases (we aim for 40 to 50), a recorded baseline, re-run after every change. (Architect, Prompt Engineer, ADK `adk eval`.)
7. **Guardrails and a threat model**: input and output callbacks, prompt-injection isolation of retrieved text, disclaimers. (Security Architect, ADK callbacks.)
8. **Structured logging with a trace ID per run**, shown live in the demo. (Architect, course lesson 4.)

Bonus: write the failure paths before coding (Workflow Architect) and use typed handoff messages between agents (handoff templates).
