# Hybrid retrieval ablation

Dense = BGE-M3 cosine; keyword = character 4-gram TF-IDF; hybrid = reciprocal rank fusion (k = 60); "dense + 2 keyword" = dense top 5 plus the best 2 keyword hits not already in it (what UNIAGENT_RETRIEVAL=hybrid does); "dense + 2 more dense" is the control with the same context size. Main query only (no planned queries), whole articles. No model calls.

## dev + held-out (132 items)

| Retrieval | Articles kept | All gold articles kept | Gold article ranked first | Misses |
|---|---|---|---|---|
| dense | 5 | 130/132 | 121/132 | c24, s12 |
| keyword | 5 | 122/132 | 105/132 | q04, q25, h01, h02, h12, c23, c30, s14, hs11, hq12 |
| hybrid | 5 | 129/132 | 118/132 | h02, c24, s12 |
| dense + 2 keyword | 7 | 131/132 | 121/132 | c24 |
| dense + 2 more dense | 7 | 131/132 | 121/132 | s12 |

## fresh (post-hoc, already used) (35 items)

| Retrieval | Articles kept | All gold articles kept | Gold article ranked first | Misses |
|---|---|---|---|---|
| dense | 5 | 33/35 | 29/35 | fc03, fq11 |
| keyword | 5 | 32/35 | 31/35 | fs01, fs05, fq10 |
| hybrid | 5 | 34/35 | 29/35 | fs05 |
| dense + 2 keyword | 7 | 35/35 | 29/35 | none |
| dense + 2 more dense | 7 | 33/35 | 29/35 | fc03, fq11 |

