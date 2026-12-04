# Run-to-run variance: agent-v10 dev set, 3 fresh runs (cache off)

Items present in every run: 71

- run 1 (`eval\runs\hard_v10_var1_results.jsonl`): 69/71 (95% interval 0.90 to 0.99)
- run 2 (`eval\runs\hard_v10_var2_results.jsonl`): 68/71 (95% interval 0.88 to 0.99)
- run 3 (`eval\runs\hard_v10_var3_results.jsonl`): 71/71 (95% interval 0.95 to 1.00)

Spread of the overall score: 68 to 71 of 71 (3 items)
- same output (verdict or answered/refused) in every run: 69/71
- same correct/incorrect status in every run: 68/71
- always correct: 68, always wrong: 0 []

Items whose correctness changed between runs:
- c22: run 1 OK (contradicted), run 2 MISS (not_addressed), run 3 OK (contradicted)
- s08: run 1 MISS (unclear), run 2 MISS (unclear), run 3 OK (lawful)
- h05: run 1 MISS (ANSWERED), run 2 MISS (ANSWERED), run 3 OK (ANSWERED)

Items whose output changed but correctness did not:
- none
