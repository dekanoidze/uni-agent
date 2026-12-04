# Router accuracy (held-out set)

Router accuracy: 44/45 (95% interval 0.88 to 1.00)
Items where the router fell back (not counted): 0

Confusion matrix (rows = expected, columns = router output):

| expected \ got | ask | claim | situation |
|---|---|---|---|
| ask | 15 | 0 | 0 |
| claim | 0 | 18 | 0 |
| situation | 0 | 1 | 11 |

Disagreements (check whether the router or the gold set is wrong; change a gold label only if clearly wrong):

- **hs09** expected situation, got claim: პირი, რომელიც თავდაცვის ძალებში ჩაირიცხა, პოლიტიკური პარტიის წევრად რჩება.
