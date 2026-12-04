# Run-to-run variance: vote dev, cache bypassed

Items present in every run: 71

- run 1 (`eval/runs/hard_vote_run1_results.jsonl`): 70/71 (95% interval 0.92 to 1.00)
- run 2 (`eval/runs/hard_vote_run2_results.jsonl`): 71/71 (95% interval 0.95 to 1.00)
- run 3 (`eval/runs/hard_vote_run3_results.jsonl`): 69/71 (95% interval 0.90 to 0.99)

Spread of the overall score: 69 to 71 of 71 (2 items)
- same output (verdict or answered/refused) in every run: 69/71
- same correct/incorrect status in every run: 68/71
- always correct: 68, always wrong: 0 []

Items whose correctness changed between runs:
- s08: run 1 MISS (unclear), run 2 OK (lawful), run 3 OK (lawful)
- s12: run 1 OK (lawful), run 2 OK (lawful), run 3 MISS (unclear)
- h05: run 1 OK (ANSWERED), run 2 OK (ANSWERED), run 3 MISS (ANSWERED)

Items whose output changed but correctness did not:
- none
