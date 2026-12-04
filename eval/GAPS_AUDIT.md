# Gaps audit (2026-12-04)

Each item says what is wrong, the evidence, and a cheap fix. "Measured" means a number from this repo.

## Where we stand
- **Fresh frozen set, run once on the final agent: 37/40** (95% interval 0.80 to 0.97; `eval/fresh_report.md`).
  Claims 14/16, situations 12/12, questions 11/12; 40/40 quotes verified, no fallbacks. The agent was pushed as
  `4237828` before the run. Misses:
  - fc03 and fq11 (same rule, Art. 3(4): the current term of an elected body may not be shortened or extended).
    **Retrieval miss**: Article 3 ("Democracy") was not in the top 5 for either text (checked offline: top hits were
    Art. 35, 24, 37, 52, 74 and 60, 35, 52, 71, 24). The model answered "not covered by the provided articles" instead of
    inventing an answer. This is a failure type the dev and held-out sets did not show: a rule whose words do not match
    its article's main topic.
  - fc06: the answer states the condition ("if it violates others' rights") but labels the claim "supported" instead
    of "conditional". The label is arguable; it was not changed after the run.
  These items were not used to change the agent.
- **Final agent: `agent-v11.2` with the adaptive vote** (3 fresh runs each, cache off; `eval/variance_v112_dev.md`,
  `eval/variance_v112_heldout.md`). Dev **68-71/71**, held-out **44-45/45**. No item was wrong in every run. Every
  situation was correct in all 6 runs. Items that still flip: c24, c28, h05 (dev) and hc16 (held-out, correct once).
  Caveat: hc01, hc16, hs02, hs07 (held-out) and c01, c28, s08, s12 (dev) informed the v11.x rules, so neither set is a
  clean generalization test any more. The unbiased number comes from the fresh frozen set, run once on this version.
- **What changed after v10**, each a general rule, measured with fresh runs:
  - v11 / v11.1: claims get an `exception` status (the article lets the claim's rule fail in some case, e.g. "only with
    X" while the article also allows it without X); extra requirements that do not break the claim count as met; the
    main statement is checked first. A condition with a verified quote can no longer produce "not_addressed" (the code
    used to override the model's own reading). First v11 wording was too broad (dev fell to 64/71: extra requirements
    were treated as exceptions); narrowed in v11.1. Fixed hc01.
  - Adaptive vote (see section 5). Fewer flips, not higher accuracy.
  - v11.2: `pending` and `exception` are rejected in situations, and situations judge only the requirements the user
    asked about. Cause found by replaying s08, s12, hs02 and hs07: the model used claim-only statuses or marked an
    unasked requirement as unknown, which forced "unclear".
  - v11.3 (dropped): an API-enforced JSON schema made the model truncate long quotes (screen: dev 68, held-out 43 with
    a new refusal on hc15); without it dev 71, held-out 44. Removed from the code (it is in commit `054a1c7`).
- Official hard-set score for `agent-v7` (v6 plus a general completeness rule for `ask`: answer every part of a
  multi-part question and list every step the article names; no test-specific hints): **67/71**
  (claims 34/36, situations 16/17, hard questions 17/18). One run.
- Misses: c28 (refused: the quote was not verbatim in Art. 33 after 3 attempts; it was correct in v6), c30 (refused:
  quote not verbatim in Art. 37; v4 to v6 answered "supported", wrong, so it is still a miss and now a safe one),
  s09 (answered lawful, expected unlawful; unstable across versions), h05 (answer omits the 1/3 initiation step in
  Art. 57(2); the label is fair, so it stays a miss).
- Correction: earlier I called h03 and h05 keyword-scorer misses. After reading the answers that was wrong: both were
  incomplete (h03 left out the Constitutional Court step of Art. 48; h05 left out the initiation step). The v7
  completeness rule fixed h03.
- History: v4 67/71; v5 66/71 and 64/71 on a second run (v5's minimum quote length rejected correct
  short quotes); v6 67/71; v7 67/71. The claims and situations prompts did not change between v6 and v7, yet c28 flipped
  (and c09, c21, c30 behaved differently): the spread between runs is a few items, so 66 to 67 means the same level.
- **Held-out set** (`eval/heldout_*.jsonl`, 18 claims, 12 situations, 15 questions; written from article text before any
  run and committed first as `93844f5`; run once on `agent-v7`; never used for tuning): **41/45**
  (claims 17/18, situations 9/12, questions 15/15; every quote verified, no fallbacks, all gold articles cited).
  Misses: hc16 (the conditional claim about who may call an extraordinary session: the model said "supported" and
  skipped the condition, the same weakness as c30), hs11 and hs12 (labelled unclear because the scenario does not say
  whether the government made the required submission or whether parliament ratified; the model assumed the missing
  fact and answered unlawful), hs02 (labelled lawful; the model said unclear, which is defensible because Art. 39(2)
  also requires parliament's consent within 48 hours and the scenario does not say what happened after notification).
  The hs02 label is arguable. Small set, one run, labels written by one person (the assistant), so treat as indicative.
- **agent-v9** (condition checklist: the model marks each condition met / not_met / unknown with a quote, code computes
  the verdict; whitespace-tolerant quote check and guarded quote repair for citations and condition quotes; thinking
  level medium; enum-constrained router). Dev 67/71 (first run 66/71 until the repair was extended to condition quotes,
  which fixed s13). Held-out **43/45** vs v7 41/45: fixed hs02, hs11, hs12 (the "assumed a missing fact" type), broken
  hc01; paired exact p = 0.63. Remaining dev misses: c29, c30 (conditional claims answered "contradicted"), s08 (said
  unclear, expected lawful), h05. Remaining held-out misses: hc01, hc16 (conditional claims answered "not_addressed").
  Caveat: the held-out item ids were read after the v9 run, so that set is partly used up; a second frozen set is
  needed before any final claim.
- **agent-v10** (v9 plus a fourth condition status, `pending`: the article makes a provision effective only after a
  future or transitional event that has not happened; a claim with a pending condition and no wrong detail becomes
  "conditional", wrong details still give "contradicted"). Cause found by reading c29: the model's answer was
  conditional, but the checklist marked "bicameral now" as not_met and the code computed "contradicted". Dev **70/71**:
  fixed c29, c30, s08, broke none (only h05 remains). Caveat: c29 and c30 were used to design the rule, so dev is
  contaminated. Held-out **43/45**, identical to v9 (fixed none, broke none); hc01 now "contradicted" (was
  "not_addressed"), hc16 still "not_addressed", both expected "conditional". The rule helps the transitional type only;
  hc16 is a skipped condition, a different failure.
- **Router after tuning** (enum-constrained output, fresh few-shot examples, minimal thinking; `eval/router_report.md`,
  `eval/router_heldout_report.md`): dev 71/71 (was 69/71), held-out 44/45 (was 41/45), no fallbacks. The one
  disagreement, hs09 ("a person who enlisted in the defence forces remains a party member"), is written as a statement, so
  "claim" is defensible; the gold label stays "situation". The router was tuned on dev, so held-out is the fairer number.
- **Measured noise of agent-v10** (3 fresh runs each, cache off; `eval/variance_v10_dev.md`, `eval/variance_v10_heldout.md`).
  Dev 69, 68, 71 of 71 (spread 3 items; mean 69.3). Held-out 43, 43, 42 of 45 (spread 1; mean 42.7). The reported 70/71
  and 43/45 sit inside these ranges. One dev run reached 71/71 by chance: c22, s08 and h05 flip between runs, so 71/71 is
  not a stable result. Stable failures: hc01 and hc16 (conditional claims, wrong in every run). Unstable: c22, s08, h05,
  hc17. Quote a version's score as a range, and treat differences of up to 3 dev items or 1 to 2 held-out items as noise.
- **Chunking experiments** (`eval/chunk_ablation_report.md`, offline, 132 items). Retrieval recall does not improve with
  smaller chunks: whole articles (78 chunks) 130/132 with all gold articles in the top 5; 500-character sentence windows
  with 100 overlap (226 chunks) 129/132; paragraphs (318) 129/132. What smaller chunks change is the text sent to the model:
  about 3,400 characters (chunk plus neighbours) instead of about 7,150, 53% less. End-to-end test of that mode
  (saved as `eval/baselines/window_*.jsonl`; the code was removed after the experiment and is in commit `054a1c7`): dev 68/71 vs 70/71 for whole articles (broke
  c11 and s12, fixed none; the needed text was present in both contexts, so this looks like run-to-run variation, not
  truncation), held-out 43/45, identical to whole articles. Conclusion: less context, same measured accuracy on held-out;
  not better, so whole articles are the only mode.
- Pattern across both sets: the agent is strong on direct facts, numbers and refusals, and weak at (a) conditions or
  exceptions inside an article and (b) saying "unclear" instead of assuming a missing fact.
- v4 misses, for history: c30, s02 (wrong sum of hours, now correct), s09 (label confirmed unlawful by the user; now
  correct), h16 (keyword check).
- Earlier history: v2 scored 66/71; v3 reached 5/5 on its misses only by naming those items in the prompt,
  which was test-tuning and has been removed.

## 1. Corpus
| Gap | Evidence | Fix |
|---|---|---|
| ~~The PDF may be older than the current text~~ (resolved) | The user checked on Matsne on 2026-12-03 and confirmed the PDF is the latest edition. Our own comparison of 76 of 78 articles with the web page also found identical article text (Articles 47 and 69 were not compared by my parser). | None. Re-check when the Constitution is amended again. |
| Only the Constitution | Organic laws and codes are absent. | Say so in answers (already done as "unclear"/refusal); optionally add a second law later. |
| Ingest tuned to this PDF | Title-wrap rule uses line width >= 70. | Re-check titles if the PDF is replaced (long titles of Art. 18, 26, 51 are correct today). |

## 2. Chunking
| Gap | Evidence | Fix |
|---|---|---|
| One vector per article blends topics in long articles | Art. 60 is 906 tokens, Art. 71 and 7 are also long and multi-topic. Measured retrieval is still hit@5 98.9%. | Not needed now; revisit only if a paragraph-level question fails. |
| ~~Paragraph numbers are stored but not used~~ (fixed) | The paragraph is now computed by code from the verified quote; the model's paragraph number is ignored. | Done. |

## 3. Embedding and retrieval
| Gap | Evidence | Fix |
|---|---|---|
| Dense search only | No sparse/lexical signal; explicit "მუხლი 13" is now handled by a regex (`named_articles`). The fresh set exposed the cost: Art. 3's rule on terms of elected bodies was not retrieved for two items (fc03, fq11), because the article's topic ("Democracy") does not match the wording. | **Tried after the freeze and not adopted** (character 4-gram TF-IDF; the end-to-end switch is in commit `054a1c7`, the offline comparison in `src/uniagent/hybrid_ablation.py`). Offline (`eval/hybrid_ablation_report.md`): rank fusion lost dense hits (129/132 vs 130/132); keeping the dense top 5 and adding the 2 best keyword hits gave 131/132, but 2 more dense hits also gave 131/132, so dev and held-out cannot tell them apart. Only on the already-used fresh set do keyword hits find Art. 3 (35/35 vs 33/35 for 7 dense hits), which is post-hoc. End to end (1 run each): dev 68/71, held-out 44/45, inside the frozen version's range; c30 failed once (vote 2–1, Art. 37 was retrieved either way). Default stays dense; the official fresh score stays 37/40. |
| Chapter title in the embedding | Tested: hit@1 91.3% -> 90.2%, MRR 0.944 -> 0.937. | Not adopted (`WITH_CHAPTER=False`). |
| Cross-references cover few articles | Only 5 of 78 articles cite another article (46, 66, 68, 71, 77). Helpers use only the top two results and add at most 3 articles. | Fine for now; s12 now gets Art. 26 through Art. 71. |
| No similarity threshold | The top score is logged in the trace but not used; refusal depends on the model. | Optionally refuse early when the best score is very low (measure first). |
| Plan step can fail silently | If the planning call errors, search falls back to the plain text. | Show "plan failed" in the trace (already recorded as `fallback`). |
| Context budget is fixed (8 articles) | Questions needing more articles are truncated. | Raise only if cross-article tests need it. |
| Article vectors were recomputed on every start | Now cached on disk in `.cache/embeddings/` (key includes model, dtype, text). | Done. |

## 4. Verifier (what the code does and does not guarantee)
Guarantees: cited articles exist and every quote appears word for word in the cited article.

| Gap | Evidence | Fix |
|---|---|---|
| Does not check the reasoning | s02 and c30: real quotes, wrong conclusion. | Cannot be solved by string checks; keep reporting accuracy honestly. |
| ~~No minimum quote length~~ (fixed) | Quotes need at least 4 words unless they are a complete sentence or the article is that short. | Done. |
| ~~Numbers in the answer are not checked~~ (fixed) | Every number in the answer must appear in the cited text or the question, or be an article/paragraph reference; otherwise the answer is retried. | Done. |
| ~~Paragraph numbers in the answer text are unchecked~~ (fixed) | See chunking. | Done. |
| Condition statuses per mode | `pending` and `exception` are meant for claims only; in v11 the model used them in situations and the verdict became "unclear". | **Fixed in v11.2**: the verifier rejects them in situations and the model retries. An API-enforced JSON schema was tried (v11.3) and dropped: it made the model truncate long quotes (hc15: 1 of 3 correct with the schema, 3 of 3 without). The schema code is in commit `054a1c7`. |
| Refusals are not verified | The model decides when to refuse. Measured: 20/20 correct on our set. | Keep monitoring with near-miss unanswerable questions. |

## 5. Agent and runtime
| Gap | Evidence | Fix |
|---|---|---|
| Generation is not deterministic | No `temperature` is set. Between two runs, c19 changed from REFUSED to correct. The disk cache hides this during demos. | **Fixed in v5**: temperature 0. Two runs: 70/71 same verdict, 66/71 vs 64/71 correct. |
| Checkpoints are written but never read | `.cache/agent_checkpoints.sqlite` is about 25 MB (166 runs); every run uses a random thread id; no resume, no human approval step, no conversation memory. | **Decision**: documented as an audit log only (no resume, no memory). Add memory only if follow-up questions are needed. |
| Single-turn only | A follow-up like "and who appoints them?" has no context. | Add thread memory if wanted. |
| ~~Router accuracy not measured~~ (measured) | Dev 71/71, held-out 44/45 after tuning (see above). | Done. |
| Run-to-run instability | The same input can get a different verdict on another run (temperature 0 does not make the thinking model deterministic). | **Adaptive vote** (`UNIAGENT_VOTES`, default 3): a second opinion on claim and situation verdicts, a third only when the first two disagree; every opinion must pass the verifier. Measured on v11.1: dev 69-71 with the vote vs 67-70 without; held-out 42-44 vs 43-44. It reduces flips; it does not raise accuracy. It cannot fix items the model gets wrong most of the time. |
| API limits and cost | Free tier: about 10 requests/minute and 500/day. The project now runs on a paid key (4M tokens and 4K requests per minute). | Pacing is an environment setting (`UNIAGENT_MIN_INTERVAL`, default 6.5 s for the free tier); with `UNIAGENT_VOTES=1` the agent still fits the free tier. Pre-run demo questions so they are cached. |
| ~~A failed extra opinion crashed the run~~ (fixed) | A network or API error in the vote's second or third opinion raised an exception and discarded the already verified first answer. | The opinion is skipped and the first answer is kept (test added). |
| ~~Network drops were not retried~~ (fixed) | Only rate-limit and 503 errors were retried; one DNS failure stopped a whole eval run. | Network errors and 500/503 are retried with backoff (`src/uniagent/llm.py`, tests added). |
| ~~Cache keyed by a hand-bumped version label~~ (fixed) | Editing a prompt without changing `PROMPT_VERSION` would have served old cached answers. | The cache key is now a hash of the exact prompt. |
| Privacy | The user's text is sent to Google's API. Paid-tier terms differ from the free tier (check the current terms before quoting them). | Do not enter real personal cases; mention in the talk. |
| ~~No "not legal advice" notice~~ (fixed) | The console banner and README say it is a study project, not legal advice. | Done. |
| Input validation is minimal | By decision: only empty and too-long text are blocked. | None (chosen). |

## 6. Evaluation
| Gap | Evidence | Fix |
|---|---|---|
| Labels written by us from the same corpus | No outside annotator. | Ask the user (done for wording) or a second reader for a sample. |
| Small sets | 71 dev items, 45 held-out. | Every score has a 95% Wilson interval, versions are compared on identical items with an exact paired test, and noise is measured with 3 fresh runs per version. |
| Dev and held-out are both partly used | Dev was tuned on; held-out failure ids were read from v9 on, and hc01, hc16, hs02 and hs07 informed the v11.x rules. | A fresh frozen set (`eval/fresh_*.jsonl`, 40 items from 21 articles no other set uses) was committed and pushed before any run; it is run once, on the final version. |
| No real cross-article questions | h03, h04, h05, h13 are multi-part but single-article. | Parked task: write 8-10 questions needing 2-3 articles, score "all gold articles retrieved" and "cited". |
| Keyword scoring could be brittle | Once in v4 (h16, word "ხელშეუვალ"). Checked on 2026-12-04 across every saved run: the only keyword-based miss is h05 (13 times), and each time the answer really omits the "more than one third of MPs" initiation step. | No change: loosening the scorer would only make it more lenient without evidence. Keep reviewing misses by hand. |
| ~~Gold list for s12 omits Art. 26~~ (fixed) | Gold is now [26, 71]. | Done. |
| Easy unanswerables | Many unanswerable questions are clearly off-topic. | Add more near-miss ones. |
| ~~Baseline compared with a retired pipeline~~ (fixed) | The memory-only baseline was checked by the old single-call pipeline's verifier and compared with that pipeline. It now uses the agent's verifier and the agent's results (`eval/baseline_report.md`); the numbers did not change. | Done. |
| ~~A committed report was stale~~ (fixed) | `eval/retrieval_ablation_report.md` predated the s12 gold fix; regenerated. | Done. |

## 7. Known limitations (not fixed on purpose)
- **hc16** ("the President convenes the extraordinary session"): the article lets the President do it only at the request
  of others; the model answers "supported" in every run. The v11.1 exception rule already names this pattern, so pushing
  the prompt further for one held-out item would be tuning to the test.
- **h05** (multi-step procedure): the answer sometimes leaves out the first step (who starts the no-confidence
  procedure). A general completeness rule is already in the prompt; voting does not apply to free-text answers.
- **The verifier checks quotes, not reasoning**: a real quote with a wrong conclusion passes (see section 4).
