# Gaps audit (2026-12-03)

Each item says what is wrong, the evidence, and a cheap fix. "Measured" means a number from this repo.

## Where we stand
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
- History: v4 67/71; v5 66/71 and 64/71 on a second run (`variance_report.md`; v5's minimum quote length rejected correct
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
  (`UNIAGENT_CHUNKING=window`, saved as `eval/baselines/window_*.jsonl`): dev 68/71 vs 70/71 for whole articles (broke
  c11 and s12, fixed none; the needed text was present in both contexts, so this looks like run-to-run variation, not
  truncation), held-out 43/45, identical to whole articles. Conclusion: less context, same measured accuracy on held-out;
  not better, so whole articles stay the default. The mode is kept as an option for larger corpora.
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
| Paragraph numbers are stored but not used | `articles.json` keeps numbered paragraphs; citations carry only the article number. Paragraph numbers the model writes in its answer are not verified. | Compute the paragraph deterministically from the verified quote and show "Article 13, paragraph 3". |

## 3. Embedding and retrieval
| Gap | Evidence | Fix |
|---|---|---|
| Dense search only | No sparse/lexical signal; explicit "მუხლი 13" is now handled by a regex (`named_articles`). | Done for citations; sparse blend skipped (needs another library, guessed weights). |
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
| No minimum quote length | In cached answers, 15 of 250 quotes have 3 words or fewer. | Require a minimum (for example 5 words) unless the article is that short. |
| Numbers in the answer are not checked | 40 of 235 cached answers contain a number that is not in any cited article (many are the user's own numbers or article numbers, so not all are errors). | Check that each number in the answer appears in the cited text, the question, or is an article/paragraph reference. |
| Paragraph numbers in the answer text are unchecked | See chunking. | Show a computed paragraph number instead. |
| Refusals are not verified | The model decides when to refuse. Measured: 20/20 correct on our set. | Keep monitoring with near-miss unanswerable questions. |

## 5. Agent and runtime
| Gap | Evidence | Fix |
|---|---|---|
| Generation is not deterministic | No `temperature` is set. Between two runs, c19 changed from REFUSED to correct. The disk cache hides this during demos. | **Fixed in v5**: temperature 0. Two runs: 70/71 same verdict, 66/71 vs 64/71 correct. |
| Checkpoints are written but never read | `.cache/agent_checkpoints.sqlite` is about 25 MB (166 runs); every run uses a random thread id; no resume, no human approval step, no conversation memory. | **Decision**: documented as an audit log only (no resume, no memory). Add memory only if follow-up questions are needed. |
| Single-turn only | A follow-up like "and who appoints them?" has no context. | Add thread memory if wanted. |
| Router accuracy not measured | `run_hard_eval --route` never run (about 70 calls). | Run once when quota allows. |
| Free-tier limits | About 10 requests/minute, about 500/day. Auto mode can use 3 calls per query. | Pre-run demo questions so they are cached; keep forced modes for the demo. |
| Privacy | The user's text is sent to Google's API; the free tier terms may allow product improvement use (check the current terms). | Do not enter real personal cases; mention in the talk. |
| No "not legal advice" notice | Neither answers nor the console show one. | Add one line to the console banner and README. |
| Input validation is minimal | By decision: only empty and too-long text are blocked. | None (chosen). |

## 6. Evaluation
| Gap | Evidence | Fix |
|---|---|---|
| Labels written by us from the same corpus | No outside annotator. | Ask the user (done for wording) or a second reader for a sample. |
| Small sets, single run | 71 hard items; no confidence intervals; one run per item. | Report counts, not percentages. Two runs done (see variance report). |
| Hard sets are now a development set | v3 was tuned on them. | Build a held-out set (10-15 new claims/situations) and score only once. |
| No real cross-article questions | h03, h04, h05, h13 are multi-part but single-article. | Parked task: write 8-10 questions needing 2-3 articles, score "all gold articles retrieved" and "cited". |
| Keyword scoring is brittle | h16 correct but marked wrong (word "ხელშეუვალ"). | Keep the raw score official; review misses by hand. |
| Gold list for s12 omits Art. 26 | It needs 71 and 26; the label has only 71. | Fix at the next label review. |
| Easy unanswerables | Many unanswerable questions are clearly off-topic. | Add more near-miss ones. |
| Stale baseline rows | q20, q22, q23, q31, q32 in `eval/baseline_report.md` use old wording. | About 5 API calls to refresh. |

## 7. Suggested order
1. Temperature 0 and a second run to measure variance (cheap).
2. Download the latest PDF, re-ingest, diff (corpus currency).
3. Show verified paragraph numbers (deterministic, visible in the demo).
4. Minimum quote length and numeric check (verifier).
5. Held-out and cross-article sets, then router accuracy.
