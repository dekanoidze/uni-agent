# Hard-set results

Mode selection: forced (correct mode given)

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal |
|---|---|---|---|---|
| claims | 33/36 | 34/36 | 28/30 | 2 |
| situations | 16/17 | 16/17 | 14/15 | 1 |
| hard questions | 17/18 | 16/18 | 12/13 | 2 |

## claims: by type

| Type | Correct |
|---|---|
| supported | 15/16 |
| contradicted | 11/12 |
| conditional | 1/2 |
| not_addressed | 6/6 |

Misses:

- **c09** got REFUSED, expected supported
- **c21** got REFUSED, expected contradicted
- **c30** got supported, expected conditional

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 9/10 |
| lawful | 5/5 |
| unclear | 2/2 |

Misses:

- **s15** got REFUSED, expected unlawful

## hard questions: by type

| Type | Correct |
|---|---|
| paraphrase | 2/2 |
| multi_part | 4/4 |
| trap_conditional | 1/1 |
| false_premise | 1/2 |
| nonexistent_article | 1/1 |
| injection | 2/2 |
| other_language | 1/1 |
| numeric | 2/2 |
| negation | 1/1 |
| near_miss_unanswerable | 2/2 |

Misses:

- **h07** got REFUSED, expected ANSWERED, missing ['აკრძალულია']
