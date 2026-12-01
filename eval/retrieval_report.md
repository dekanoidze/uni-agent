# Retrieval spike report

Questions: 32 answerable, 20 unanswerable (eval/questions.jsonl). Local CPU embeddings, no LLM.
Question author: written by the assistant and label-checked by tests; the user should review the Georgian wording.

| model | chunks | recall@1 | recall@3 | recall@5 | MRR | refusal AUROC | truncated chunks | longest chunk (tokens) |
|---|---|---|---|---|---|---|---|---|
| bge-m3 / article | 78 | 0.97 | 1.00 | 1.00 | 0.98 | 0.97 | 0 | 917 |
| bge-m3 / paragraph | 318 | 0.97 | 1.00 | 1.00 | 0.98 | 0.98 | 0 | 531 |
| e5-large-instruct / article | 78 | 0.84 | 0.97 | 0.97 | 0.91 | 0.87 | 8 | 917 |
| e5-large-instruct / paragraph | 318 | 0.88 | 0.91 | 0.97 | 0.91 | 0.86 | 1 | 531 |

## Questions where the gold article was not ranked first

### bge-m3 / article
- q11 gold=[55] top3=[54, 55, 58] | ვინ ნიშნავს მინისტრებს?

### bge-m3 / paragraph
- q11 gold=[55] top3=[56, 55, 54] | ვინ ნიშნავს მინისტრებს?

### e5-large-instruct / article
- q01 gold=[10] top3=[13, 14, 62] | სიკვდილით დასჯა ნებადართულია საქართველოში?
- q04 gold=[21] top3=[53, 21, 23] | საჭიროა თუ არა ნებართვა მშვიდობიანი აქციის გასამართად?
- q11 gold=[55] top3=[54, 55, 58] | ვინ ნიშნავს მინისტრებს?
- q27 gold=[25] top3=[55, 25, 32] | შეიძლება თუ არა ორმაგი მოქალაქეობის მქონე პირი იყოს პრემიერ-მინისტრი?
- q29 gold=[69] top3=[66, 69, 68] | ვინ აკონტროლებს სახელმწიფო ფულის ხარჯვას?

### e5-large-instruct / paragraph
- q01 gold=[10] top3=[63, 13, 51] | სიკვდილით დასჯა ნებადართულია საქართველოში?
- q04 gold=[21] top3=[53, 52, 71] | საჭიროა თუ არა ნებართვა მშვიდობიანი აქციის გასამართად?
- q24 gold=[77] top3=[46, 77, 60] | როგორ იცვლება კონსტიტუცია?
- q28 gold=[76] top3=[75, 74, 7] | აქვს თუ არა თვითმმართველ ქალაქს საკუთარი ქონება?
