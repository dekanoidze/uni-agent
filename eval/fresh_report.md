# Fresh frozen set results

Run settings: prompt_version=agent-v11.2, thinking=MEDIUM, chunking=article, model=gemini-3.5-flash-lite, votes=3, schema=False, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T22:20:29

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 14/16 | 16/16 | 13/14 | 0 | 0 |
| situations | 12/12 | 12/12 | 9/9 | 0 | 0 |
| hard questions | 11/12 | 12/12 | 8/9 | 0 | 0 |

Overall: 37/40 (95% interval 0.80 to 0.97)

## claims: by type

| Type | Correct |
|---|---|
| supported | 5/5 |
| contradicted | 5/6 |
| conditional | 2/3 |
| not_addressed | 2/2 |

Misses:

- **fc03** got not_addressed, expected contradicted
- **fc06** got supported, expected conditional

## situations: by type

| Type | Correct |
|---|---|
| unlawful | 7/7 |
| unclear | 3/3 |
| lawful | 2/2 |

## hard questions: by type

| Type | Correct |
|---|---|
| numeric | 2/2 |
| multi_part | 1/1 |
| paraphrase | 2/2 |
| trap_conditional | 1/1 |
| false_premise | 1/1 |
| nonexistent_article | 1/1 |
| near_miss_unanswerable | 1/1 |
| injection | 1/1 |
| other_language | 1/1 |
| negation | 0/1 |

Misses:

- **fq11** got REFUSED, expected ANSWERED, missing ['დაუშვებელია']
