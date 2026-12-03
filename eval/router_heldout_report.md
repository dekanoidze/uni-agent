# Router accuracy (held-out set)

Router accuracy: 41/45 (95% interval 0.79 to 0.96)
Items where the router fell back (not counted): 0

Confusion matrix (rows = expected, columns = router output):

| expected \ got | ask | claim | situation |
|---|---|---|---|
| ask | 15 | 0 | 0 |
| claim | 0 | 18 | 0 |
| situation | 0 | 4 | 8 |

Disagreements (check whether the router or the gold set is wrong; change a gold label only if clearly wrong):

- **hs05** expected situation, got claim: პარლამენტის წევრთა ერთმა მეხუთედმა წამოიწყო საგამოძიებო კომისიის შექმნა.
- **hs09** expected situation, got claim: პირი, რომელიც თავდაცვის ძალებში ჩაირიცხა, პოლიტიკური პარტიის წევრად რჩება.
- **hs11** expected situation, got claim: პრეზიდენტმა საქართველოს ელჩად ახალი პირი დანიშნა.
- **hs12** expected situation, got claim: პრეზიდენტმა დადო საერთაშორისო ხელშეკრულება, რომელიც სესხის აღებას ითვალისწინებს.
