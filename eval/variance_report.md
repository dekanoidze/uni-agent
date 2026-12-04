# Run-to-run variance: agent-v5 dev set, temperature 0, cache bypassed on run 2

Items present in every run: 71

- run 1 (`eval\hard_results_run1.jsonl`): 66/71 (95% interval 0.85 to 0.97)
- run 2 (`eval\hard_results_run2.jsonl`): 64/71 (95% interval 0.81 to 0.95)

Spread of the overall score: 64 to 66 of 71 (2 items)
- same output (verdict or answered/refused) in every run: 70/71
- same correct/incorrect status in every run: 69/71
- always correct: 64, always wrong: 5 ['c09', 'c21', 'c30', 's15', 'h07']

Items whose correctness changed between runs:
- h03: run 1 OK (ANSWERED), run 2 MISS (ANSWERED)
- h05: run 1 OK (ANSWERED), run 2 MISS (ANSWERED)

Items whose output changed but correctness did not:
- c30: run 1 supported, run 2 REFUSED
