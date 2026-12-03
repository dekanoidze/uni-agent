# Router accuracy (dev sets)

Router accuracy: 69/71 (95% interval 0.90 to 0.99)
Items where the router fell back (not counted): 0

Confusion matrix (rows = expected, columns = router output):

| expected \ got | ask | claim | situation |
|---|---|---|---|
| ask | 18 | 0 | 0 |
| claim | 0 | 36 | 0 |
| situation | 1 | 1 | 15 |

Disagreements (check whether the router or the gold set is wrong; change a gold label only if clearly wrong):

- **s08** expected situation, got ask: მე 41 წლის ვარ და საქართველოში 16 წელია ვცხოვრობ. აკმაყოფილებს თუ არა ეს პრეზიდენტად არჩევის ასაკისა და ცხოვრების მოთხოვნას?
- **s13** expected situation, got claim: საგანგებო მდგომარეობის დროს პრეზიდენტმა დეკრეტით შეზღუდა განათლების მიღების უფლება.
