# Answer pipeline evaluation

Model: `gemini-3.5-flash-lite`. Retrieval: BGE-M3, top 5 whole articles. One LLM call per question (+ up to 2 retries if the quote check fails).
All numbers are computed by code from `eval/answer_results.jsonl`; there is no LLM judge.

| Metric | Value |
|---|---|
| Answerable questions | 32 |
| Retrieval hit@5 (gold article was shown to the model) | 100% |
| Answered with verified quotes | 100% |
| **Correct article cited (answerable)** | **100%** |
| False refusals (answerable) | 0% |
| Unanswerable questions | 20 |
| **Correct refusals (unanswerable)** | **100%** |
| Hallucinated answers (unanswerable) | 0% |
| Questions where the quote check failed after retries | 0 |
| Run errors | 0 |

## Failures

none
