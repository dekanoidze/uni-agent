# Baseline: same model, no retrieval, no retries

Model: `gemini-3.5-flash-lite`. The model answers from memory. The same code verifier checks its quotes.
Pipeline column is computed from `eval/answer_results.jsonl`.

| Metric (answerable questions unless noted) | Baseline (memory only) | Pipeline (retrieval + verifier) |
|---|---|---|
| Correct article cited AND quote verified | 0% | 100% |
| Cites the correct article number (ignoring the quote) | 12 of 32 (38%) | 32 of 32 (100%) |
| Quotes that are not verbatim in the cited article | 28 of 32 | 0 of 32 |
| Cites an article that does not exist | 3 of 32 | 0 of 32 |
| Unanswerable (20): model itself refused | 20 of 20 | 20 of 20 |
| Unanswerable (20): answered with a made-up quote (blocked only by the check) | 0 | 0 |

Reading: from memory the model is unreliable on WHICH article and fabricates quotes.
Counting a failed quote check as a refusal makes the baseline's refusal rate look better than it is, so the 'itself refused' row is the honest one.

