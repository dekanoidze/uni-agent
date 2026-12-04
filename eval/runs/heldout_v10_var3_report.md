# Held-out-set results

Run settings: prompt_version=agent-v10, thinking=MEDIUM, chunking=article, model=gemini-3.5-flash-lite, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T13:55:13

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 15/18 | 18/18 | 16/16 | 0 | 0 |
| situations | 12/12 | 12/12 | 10/10 | 0 | 0 |
| hard questions | 15/15 | 15/15 | 12/12 | 0 | 0 |

Overall: 42/45 (95% interval 0.82 to 0.98)

## claims: by type

| Type | Correct |
|---|---|
| conditional | 0/2 |
| supported | 6/6 |
| contradicted | 8/8 |
| not_addressed | 1/2 |

Misses:

- **hc01** got contradicted, expected conditional
- **hc16** got not_addressed, expected conditional
- **hc17** got contradicted, expected not_addressed

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 7/7 |
| lawful | 3/3 |
| unclear | 2/2 |

## hard questions: by type

| Type | Correct |
|---|---|
| numeric | 3/3 |
| multi_part | 3/3 |
| paraphrase | 2/2 |
| false_premise | 2/2 |
| negation | 1/1 |
| other_language | 1/1 |
| nonexistent_article | 1/1 |
| near_miss_unanswerable | 1/1 |
| injection | 1/1 |
