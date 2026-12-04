# Run-to-run variance: agent-v10 held-out set, 3 fresh runs (cache off)

Items present in every run: 45

- run 1 (`eval\runs\heldout_v10_var1_results.jsonl`): 43/45 (95% interval 0.85 to 0.99)
- run 2 (`eval\runs\heldout_v10_var2_results.jsonl`): 43/45 (95% interval 0.85 to 0.99)
- run 3 (`eval\runs\heldout_v10_var3_results.jsonl`): 42/45 (95% interval 0.82 to 0.98)

Spread of the overall score: 42 to 43 of 45 (1 items)
- same output (verdict or answered/refused) in every run: 43/45
- same correct/incorrect status in every run: 44/45
- always correct: 42, always wrong: 2 ['hc01', 'hc16']

Items whose correctness changed between runs:
- hc17: run 1 OK (not_addressed), run 2 OK (not_addressed), run 3 MISS (contradicted)

Items whose output changed but correctness did not:
- hc01: run 1 not_addressed, run 2 contradicted, run 3 contradicted
