# Hard-set results

Run settings: prompt_version=agent-v11.1, thinking=MEDIUM, chunking=article, model=gemini-3.5-flash-lite, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T18:00:45

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 35/36 | 36/36 | 30/30 | 0 | 0 |
| situations | 15/17 | 17/17 | 15/15 | 0 | 0 |
| hard questions | 17/18 | 18/18 | 13/13 | 0 | 0 |

Overall: 67/71 (95% interval 0.86 to 0.98)

## claims: by type

| Type | Correct |
|---|---|
| supported | 16/16 |
| contradicted | 11/12 |
| conditional | 2/2 |
| not_addressed | 6/6 |

Misses:

- **c28** got supported, expected contradicted

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 10/10 |
| lawful | 3/5 |
| unclear | 2/2 |

Misses:

- **s08** got unclear, expected lawful
- **s12** got unclear, expected lawful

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
