# Baseline: same model, no retrieval, no retries

Model: `gemini-3.5-flash-lite`. Memory only: the model answers from what it remembers. Both columns are checked by the agent's verifier. Agent column: `eval/questions_results.jsonl`.

| Metric | Memory only | Agent (retrieval + verifier) |
|---|---|---|
| Answerable (32): correct article cited and every quote verified | 0 | 32 |
| Answerable (32): correct article number cited (quote ignored) | 12 | 32 |
| Answerable (32): answer contains a quote that is not in the cited article | 28 | 0 |
| Answerable (32): answer cites an article that does not exist | 3 | 0 |
| Unanswerable (20): the model itself refused | 20 | 20 |

Reading: from memory the model often cites the wrong article and invents quotes; the agent shows only answers whose quotes were found in the article text.
