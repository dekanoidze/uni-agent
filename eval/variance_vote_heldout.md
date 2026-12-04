# Run-to-run variance: vote held-out, cache bypassed

Items present in every run: 45

- run 1 (`eval/runs/heldout_vote_run1_results.jsonl`): 43/45 (95% interval 0.85 to 0.99)
- run 2 (`eval/runs/heldout_vote_run2_results.jsonl`): 42/45 (95% interval 0.82 to 0.98)
- run 3 (`eval/runs/heldout_vote_run3_results.jsonl`): 44/45 (95% interval 0.88 to 1.00)

Spread of the overall score: 42 to 44 of 45 (2 items)
- same output (verdict or answered/refused) in every run: 42/45
- same correct/incorrect status in every run: 42/45
- always correct: 41, always wrong: 1 ['hc16']

Items whose correctness changed between runs:
- hc17: run 1 OK (not_addressed), run 2 MISS (contradicted), run 3 OK (not_addressed)
- hs02: run 1 OK (lawful), run 2 MISS (unclear), run 3 OK (lawful)
- hs07: run 1 MISS (unclear), run 2 OK (lawful), run 3 OK (lawful)

Items whose output changed but correctness did not:
- none
