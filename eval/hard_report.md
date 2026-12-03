# Hard-set results

Mode selection: forced (correct mode given)

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal |
|---|---|---|---|---|
| claims | 34/36 | 34/36 | 28/30 | 2 |
| situations | 16/17 | 17/17 | 15/15 | 0 |
| hard questions | 17/18 | 18/18 | 13/13 | 0 |

## claims: by type

| Type | Correct |
|---|---|
| supported | 16/16 |
| contradicted | 11/12 |
| conditional | 1/2 |
| not_addressed | 6/6 |

Misses:

- **c28** got REFUSED, expected contradicted; verifier said: quote not found verbatim in article 33
- **c30** got REFUSED, expected conditional; verifier said: quote not found verbatim in article 37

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
