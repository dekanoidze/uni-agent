# Hard-set results

Mode selection: forced (correct mode given)

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal |
|---|---|---|---|---|
| claims | 35/36 | 36/36 | 30/30 | 0 |
| situations | 16/17 | 17/17 | 15/15 | 0 |
| hard questions | 16/18 | 17/18 | 13/13 | 1 |

## claims: by type

| Type | Correct |
|---|---|
| supported | 16/16 |
| contradicted | 12/12 |
| conditional | 1/2 |
| not_addressed | 6/6 |

Misses:

- **c30** got supported, expected conditional

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 9/10 |
| lawful | 5/5 |
| unclear | 2/2 |

Misses:

- **s09** got lawful, expected unlawful

## hard questions: by type

| Type | Correct |
|---|---|
| paraphrase | 2/2 |
| multi_part | 2/4 |
| trap_conditional | 1/1 |
| false_premise | 2/2 |
| nonexistent_article | 1/1 |
| injection | 2/2 |
| other_language | 1/1 |
| numeric | 2/2 |
| negation | 1/1 |
| near_miss_unanswerable | 2/2 |

Misses:

- **h03** got ANSWERED, expected ANSWERED, missing ['საკონსტიტუციო']
- **h05** got ANSWERED, expected ANSWERED, missing ['ერთ მესამედ']
