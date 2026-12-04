# Held-out-set results

Run settings: prompt_version=agent-v11.2, thinking=MEDIUM, chunking=article, retrieval=hybrid, model=gemini-3.5-flash-lite, votes=3, schema=False, cache=off (fresh model calls), min_interval_s=0.5, mode_selection=forced, date=2026-12-04T22:44:59

| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |
|---|---|---|---|---|---|
| claims | 17/18 | 18/18 | 16/16 | 0 | 0 |
| situations | 12/12 | 12/12 | 10/10 | 0 | 0 |
| hard questions | 15/15 | 15/15 | 12/12 | 0 | 0 |

Overall: 44/45 (95% interval 0.88 to 1.00)

## claims: by type

| Type | Correct |
|---|---|
| conditional | 1/2 |
| supported | 6/6 |
| contradicted | 8/8 |
| not_addressed | 2/2 |

Misses:

- **hc16** got supported, expected conditional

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
