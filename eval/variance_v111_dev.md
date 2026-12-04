# Run-to-run variance: v11.1 dev, 3 runs

Items present in every run: 71

- run 1 (`eval/runs/hard_v111_run1_results.jsonl`): 69/71 (95% interval 0.90 to 0.99)
- run 2 (`eval/runs/hard_v111_run2_results.jsonl`): 67/71 (95% interval 0.86 to 0.98)
- run 3 (`eval/runs/hard_v111_run3_results.jsonl`): 70/71 (95% interval 0.92 to 1.00)

Spread of the overall score: 67 to 70 of 71 (3 items)
- same output (verdict or answered/refused) in every run: 68/71
- same correct/incorrect status in every run: 68/71
- always correct: 67, always wrong: 1 ['h05']

Items whose correctness changed between runs:
- c28: run 1 OK (contradicted), run 2 MISS (supported), run 3 OK (contradicted)
- s08: run 1 MISS (unclear), run 2 MISS (unclear), run 3 OK (lawful)
- s12: run 1 OK (lawful), run 2 MISS (unclear), run 3 OK (lawful)

Items whose output changed but correctness did not:
- none
