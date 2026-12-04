# Hard-set results

Run settings: prompt_version=agent-v11.2, thinking=MEDIUM, chunking=article, retrieval=hybrid, model=gemini-3.5-flash-lite, votes=3, schema=False, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T22:33:21

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 34/36 | 36/36 | 29/30 | 0 | 0 |
| situations | 17/17 | 17/17 | 15/15 | 0 | 0 |
| hard questions | 17/18 | 18/18 | 13/13 | 0 | 0 |

Overall: 68/71 (95% interval 0.88 to 0.99)

## claims: by type

| Type | Correct |
|---|---|
| supported | 16/16 |
| contradicted | 11/12 |
| conditional | 1/2 |
| not_addressed | 6/6 |

Misses:

- **c24** got not_addressed, expected contradicted
- **c30** got supported, expected conditional

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 10/10 |
| lawful | 5/5 |
| unclear | 2/2 |

## hard questions: by type

| Type | Correct |
|---|---|
| paraphrase | 2/2 |
| multi_part | 3/4 |
| trap_conditional | 1/1 |
| false_premise | 2/2 |
| nonexistent_article | 1/1 |
| injection | 2/2 |
| other_language | 1/1 |
| numeric | 2/2 |
| negation | 1/1 |
| near_miss_unanswerable | 2/2 |

Misses:

- **h05** got ANSWERED, expected ANSWERED, missing ['ერთ მესამედ']
