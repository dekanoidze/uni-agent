# Hard-set results

Mode selection: forced (correct mode given)

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal |
|---|---|---|---|---|
| claims | 35/36 | 36/36 | 30/30 | 0 |
| situations | 15/17 | 17/17 | 15/15 | 0 |
| hard questions | 17/18 | 18/18 | 13/13 | 0 |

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
| lawful | 4/5 |
| unclear | 2/2 |

Misses:

- **s02** got unlawful, expected lawful
- **s09** got lawful, expected unlawful

## hard questions: by type

| Type | Correct |
|---|---|
| paraphrase | 2/2 |
| multi_part | 4/4 |
| trap_conditional | 1/1 |
| false_premise | 2/2 |
| nonexistent_article | 1/1 |
| injection | 2/2 |
| other_language | 1/1 |
| numeric | 2/2 |
| negation | 0/1 |
| near_miss_unanswerable | 2/2 |

Misses:

- **h16** got ANSWERED, expected ANSWERED, missing ['ხელშეუვალ']
