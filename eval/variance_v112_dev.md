# Run-to-run variance: agent-v11.2 + vote, dev, 3 fresh runs

Items present in every run: 71

- run 1 (`eval/runs/hard_v112_run1_results.jsonl`): 71/71 (95% interval 0.95 to 1.00)
- run 2 (`eval/runs/hard_v112_run2_results.jsonl`): 68/71 (95% interval 0.88 to 0.99)
- run 3 (`eval/runs/hard_v112_run3_results.jsonl`): 70/71 (95% interval 0.92 to 1.00)

Spread of the overall score: 68 to 71 of 71 (3 items)
- same output (verdict or answered/refused) in every run: 69/71
- same correct/incorrect status in every run: 68/71
- always correct: 68, always wrong: 0 []

Items whose correctness changed between runs:
- c24: run 1 OK (contradicted), run 2 MISS (not_addressed), run 3 OK (contradicted)
- c28: run 1 OK (contradicted), run 2 MISS (conditional), run 3 OK (contradicted)
- h05: run 1 OK (ANSWERED), run 2 MISS (ANSWERED), run 3 MISS (ANSWERED)

Items whose output changed but correctness did not:
- none
