# Hard-set results

Run settings: prompt_version=agent-v11, thinking=MEDIUM, chunking=article, model=gemini-3.5-flash-lite, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T14:32:46

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 30/36 | 36/36 | 30/30 | 0 | 0 |
| situations | 17/17 | 17/17 | 15/15 | 0 | 0 |
| hard questions | 17/18 | 18/18 | 13/13 | 0 | 0 |

Overall: 64/71 (95% interval 0.81 to 0.95)

## claims: by type

| Type | Correct |
|---|---|
| supported | 12/16 |
| contradicted | 10/12 |
| conditional | 2/2 |
| not_addressed | 6/6 |

Misses:

- **c01** got conditional, expected supported
- **c07** got conditional, expected supported
- **c14** got conditional, expected supported
- **c15** got conditional, expected supported
- **c22** got conditional, expected contradicted
- **c28** got conditional, expected contradicted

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
