# Gaps audit (2026-12-03)

Each item says what is wrong, the evidence, and a cheap fix. "Measured" means a number from this repo.

## Where we stand
- Official hard-set score for `agent-v4` (no test-specific hints): **67/71**
  (claims 35/36, situations 15/17, hard questions 17/18; every quote verified).
- Misses: c30 (model skipped the Art. 37 condition), s02 (correct quote, wrong sum of hours),
  s09 (label confirmed unlawful by the user: the Speaker's fallback in Art. 46(6) does not cancel the president's duty in Art. 46(2); the model confused a remedy with permission), h16 (answer is correct; the keyword check wanted the word "ხელშეუვალ").
- Earlier history: v2 scored 66/71; v3 reached 5/5 on its misses only by naming those items in the prompt,
  which was test-tuning and has been removed.

## 1. Corpus
| Gap | Evidence | Fix |
|---|---|---|
| The PDF may be older than the current text | Matsne lists a consolidated version of 29/06/2020 (law 6500-რს, "contains a transitional provision"); our PDF carries amendments of 2017-10-19 and 2018-04-02 only. | Compared 76 of 78 articles with the current Matsne page: the article text is identical apart from chapter headings and footnote lines. Articles 47 and 69 were not compared (my quick parser missed them). The 2020 transitional provision is not in our corpus. Download the latest PDF, re-run `ingest`, diff. |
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
| Generation is not deterministic | No `temperature` is set. Between two runs, c19 changed from REFUSED to correct. The disk cache hides this during demos. | Set temperature to 0 and re-run twice to measure variance. |
| Checkpoints are written but never read | `.cache/agent_checkpoints.sqlite` is about 25 MB (166 runs); every run uses a random thread id; no resume, no human approval step, no conversation memory. | Either use them (follow-up questions in one thread) or say honestly they are an audit log. |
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
| Small sets, single run | 71 hard items; no confidence intervals; one run per item. | Report counts, not percentages; run twice after temperature 0. |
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
