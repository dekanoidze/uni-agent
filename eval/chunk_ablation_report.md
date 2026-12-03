# Chunking ablation (offline, no API)

132 items with a gold article (dev 92, held-out 40). Search text = raw item text, no planning step, top 5. Sliding chunks are sentence-aligned windows of about N characters with O characters of overlap, labelled S<N>/<O>; each embedded chunk starts with the article number and title.

`parent` = the model gets the whole article of the top-5 distinct articles (no context lost). `chunks only` = the model gets only the 5 best chunks. `chunk+neighbours` = the 5 best chunks plus the chunk before and after each (characters counted once per chunk, so overlap is counted twice).

## All items (n=132)

| Variant | chunks | avg chunk chars | parent: any@1 | parent: any@5 | parent: all gold in top 5 | parent: MRR | parent: chars sent | chunks only: all gold | chunks only: chars | chunk+neighbours: chars |
|---|---|---|---|---|---|---|---|---|---|---|
| A (current, whole article) | 78 | 1043 | 91.7% | 131/132 | 130/132 (95% interval 0.95 to 1.00) | 0.949 | 7152 | 130/132 | 7152 | 7152 |
| PARA (paragraphs) | 318 | 252 | 95.5% | 131/132 | 129/132 (95% interval 0.94 to 0.99) | 0.973 | 7571 | 128/132 | 1722 | 3180 |
| S250/50 | 449 | 183 | 93.9% | 129/132 | 128/132 (95% interval 0.92 to 0.99) | 0.958 | 7519 | 128/132 | 956 | 1955 |
| S300/60 | 368 | 225 | 92.4% | 131/132 | 130/132 (95% interval 0.95 to 1.00) | 0.952 | 7435 | 130/132 | 1177 | 2298 |
| S350/70 | 321 | 260 | 93.9% | 131/132 | 130/132 (95% interval 0.95 to 1.00) | 0.963 | 7417 | 130/132 | 1383 | 2565 |
| S400/80 | 287 | 294 | 92.4% | 130/132 | 129/132 (95% interval 0.94 to 0.99) | 0.953 | 7503 | 128/132 | 1555 | 2755 |
| S500/100 | 226 | 377 | 93.2% | 131/132 | 129/132 (95% interval 0.94 to 0.99) | 0.961 | 7654 | 129/132 | 2003 | 3384 |
| S600/120 | 193 | 444 | 92.4% | 131/132 | 129/132 (95% interval 0.94 to 0.99) | 0.955 | 7668 | 129/132 | 2410 | 3982 |
| S800/160 | 152 | 572 | 93.2% | 131/132 | 130/132 (95% interval 0.95 to 1.00) | 0.960 | 7530 | 130/132 | 3143 | 4734 |

## Held-out items only (n=40)

| Variant | chunks | avg chunk chars | parent: any@1 | parent: any@5 | parent: all gold in top 5 | parent: MRR | parent: chars sent | chunks only: all gold | chunks only: chars | chunk+neighbours: chars |
|---|---|---|---|---|---|---|---|---|---|---|
| A (current, whole article) | 78 | 1043 | 92.5% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.963 | 7618 | 40/40 | 7618 | 7618 |
| PARA (paragraphs) | 318 | 252 | 95.0% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.975 | 7325 | 40/40 | 1740 | 3280 |
| S250/50 | 449 | 183 | 92.5% | 38/40 | 38/40 (95% interval 0.83 to 0.99) | 0.945 | 7677 | 38/40 | 919 | 1863 |
| S300/60 | 368 | 225 | 92.5% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.952 | 7704 | 40/40 | 1171 | 2349 |
| S350/70 | 321 | 260 | 97.5% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.988 | 7665 | 40/40 | 1376 | 2631 |
| S400/80 | 287 | 294 | 92.5% | 39/40 | 39/40 (95% interval 0.87 to 1.00) | 0.954 | 7893 | 39/40 | 1590 | 2789 |
| S500/100 | 226 | 377 | 92.5% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.963 | 7976 | 40/40 | 2010 | 3365 |
| S600/120 | 193 | 444 | 90.0% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.950 | 8102 | 40/40 | 2454 | 4107 |
| S800/160 | 152 | 572 | 92.5% | 40/40 | 40/40 (95% interval 0.91 to 1.00) | 0.963 | 7934 | 40/40 | 3212 | 5005 |

## Items where A and a variant differ (parent delivery, all gold in top 5)

- PARA: gains 0 []; loses 1 ['c23']
- S250/50: gains 0 []; loses 2 ['hs06', 'hs07']
- S300/60: gains 0 []; loses 0 []
- S350/70: gains 0 []; loses 0 []
- S400/80: gains 0 []; loses 1 ['hs06']
- S500/100: gains 0 []; loses 1 ['c23']
- S600/120: gains 0 []; loses 1 ['c23']
- S800/160: gains 0 []; loses 0 []
