# Run-to-run variance: agent-v11.2 + vote, held-out, 3 fresh runs

Items present in every run: 45

- run 1 (`eval/runs/heldout_v112_run1_results.jsonl`): 44/45 (95% interval 0.88 to 1.00)
- run 2 (`eval/runs/heldout_v112_run2_results.jsonl`): 44/45 (95% interval 0.88 to 1.00)
- run 3 (`eval/runs/heldout_v112_run3_results.jsonl`): 45/45 (95% interval 0.92 to 1.00)

Spread of the overall score: 44 to 45 of 45 (1 items)
- same output (verdict or answered/refused) in every run: 44/45
- same correct/incorrect status in every run: 44/45
- always correct: 44, always wrong: 0 []

Items whose correctness changed between runs:
- hc16: run 1 MISS (supported), run 2 MISS (supported), run 3 OK (conditional)

Items whose output changed but correctness did not:
- none
