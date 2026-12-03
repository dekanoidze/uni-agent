# Retrieval ablation (offline)

Items with a gold article: 92 (questions, hard questions, claims, situations). Search text = the raw item text, no planning step.

## A. Chapter title in the embedded text

| Variant | hit@1 | hit@3 | hit@5 | all gold in top 5 | MRR |
|---|---|---|---|---|---|
| title only (current) | 91.3% | 96.7% | 98.9% | 98.9% | 0.944 |
| title + chapter | 90.2% | 97.8% | 98.9% | 97.8% | 0.937 |

Items whose best gold rank changed: 7
- q01: best rank 1 -> 2
- h07: best rank 4 -> 3
- h16: best rank 2 -> 3
- c23: best rank 4 -> 5
- c24: best rank 7 -> 6
- c26: best rank 2 -> 1
- s14: best rank 1 -> 2

## B. Context assembly (top 5 search vs search + named articles + cross-references)

| Context | all gold articles present | any gold present |
|---|---|---|
| plain top 5 | 91/92 | 91/92 |
| with context helpers | 91/92 | 91/92 |

Newly complete thanks to the helpers:
- none on these items
