"""Offline retrieval comparison: dense (BGE-M3) vs keyword (character 4-gram TF-IDF) vs combinations of the two.

Run: python -m uniagent.hybrid_ablation   -> eval/hybrid_ablation_report.md
No model calls. Uses the labelled dev and held-out items; the fresh set is reported separately as a post-hoc check
because it was already used for the final score. The agent itself stays dense-only (no gain on dev and held-out).
"""

from __future__ import annotations

import re
from functools import lru_cache

import numpy as np

from uniagent import evalsets as E
from uniagent import retrieve as R

TOP = 5
KEYWORD_EXTRA = 2
# Keywords are character 4-grams inside words, so Georgian inflections ("ვადა", "ვადის") still share most features.
NGRAM = 4
RRF_K = 60  # the usual constant from the reciprocal rank fusion paper; not tuned here


def _ngrams(text: str) -> list[str]:
    grams: list[str] = []
    for w in re.findall(r"\w+", text.lower()):
        w = f" {w} "
        grams += [w[i:i + NGRAM] for i in range(max(1, len(w) - NGRAM + 1))]
    return grams


def _tfidf(counts: dict[str, int], idf: dict[str, float]) -> dict[str, float]:
    """Sublinear tf times idf, L2-normalised."""
    v = {g: (1 + np.log(c)) * idf[g] for g, c in counts.items() if g in idf}
    norm = float(np.sqrt(sum(x * x for x in v.values()))) or 1.0
    return {g: x / norm for g, x in v.items()}


def _counts(text: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for g in _ngrams(text):
        out[g] = out.get(g, 0) + 1
    return out


@lru_cache(maxsize=1)
def _lexical_index() -> tuple[list[dict[str, float]], dict[str, float]]:
    """TF-IDF vectors over the same article chunks the dense index uses."""
    counts = [_counts(c["text"]) for c in R.article_chunks(R.load_articles())]
    df: dict[str, int] = {}
    for tf in counts:
        for g in tf:
            df[g] = df.get(g, 0) + 1
    idf = {g: float(np.log((1 + len(counts)) / (1 + d)) + 1) for g, d in df.items()}
    return [_tfidf(tf, idf) for tf in counts], idf


def lexical_scores(question: str) -> np.ndarray:
    vecs, idf = _lexical_index()
    q = _tfidf(_counts(question), idf)
    return np.array([sum(w * v.get(g, 0.0) for g, w in q.items()) for v in vecs])


def fused_order(dense: np.ndarray, lexical: np.ndarray) -> np.ndarray:
    """Indices ranked by reciprocal rank fusion of two score arrays (higher score = better)."""
    rank_d = np.empty(len(dense), dtype=int)
    rank_d[np.argsort(-dense)] = np.arange(len(dense))
    rank_l = np.empty(len(lexical), dtype=int)
    rank_l[np.argsort(-lexical)] = np.arange(len(lexical))
    fused = 1.0 / (RRF_K + 1 + rank_d) + 1.0 / (RRF_K + 1 + rank_l)
    return np.argsort(-fused, kind="stable")


def orders(items: list[dict]) -> dict[str, list[list[int]]]:
    numbers, doc = R._passage_vectors()
    qv = R._encoder().encode([i["text"] for i in items], normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    out: dict[str, list[list[int]]] = {"dense": [], "keyword": [], "hybrid": [], "dense + 2 keyword": [], "dense + 2 more dense": []}
    for it, q in zip(items, qv):
        dense, lex = doc @ q, lexical_scores(it["text"])
        d = [numbers[i] for i in np.argsort(-dense)]
        k = [numbers[i] for i in np.argsort(-lex)]
        out["dense"].append(d)
        out["keyword"].append(k)
        out["hybrid"].append([numbers[i] for i in fused_order(dense, lex)])
        out["dense + 2 keyword"].append(d[:TOP] + [n for n in k if n not in d[:TOP]][:KEYWORD_EXTRA])
        out["dense + 2 more dense"].append(d)
    return out


def score(items: list[dict], ranked: list[list[int]], size: int) -> dict:
    allk = sum(set(it["gold"]) <= set(r[:size]) for it, r in zip(items, ranked))
    any1 = sum(r[0] in it["gold"] for it, r in zip(items, ranked))
    misses = [it["id"] for it, r in zip(items, ranked) if not set(it["gold"]) <= set(r[:size])]
    return {"all_gold": allk, "gold_first": any1, "n": len(items), "misses": misses, "size": size}


def main() -> None:
    groups = {"dev + held-out": E.gold_items(E.DEV) + E.gold_items(E.HELDOUT),
              "fresh (post-hoc, already used)": E.gold_items(E.FRESH)}
    md = ["# Hybrid retrieval ablation", "",
          f"Dense = BGE-M3 cosine; keyword = character {NGRAM}-gram TF-IDF; hybrid = reciprocal rank fusion "
          f"(k = {RRF_K}); \"dense + 2 keyword\" = dense top {TOP} plus the best {KEYWORD_EXTRA} keyword hits not already in "
          "it; \"dense + 2 more dense\" is the control with the same context size. "
          "Main query only (no planned queries), whole articles. No model calls.", ""]
    for label, items in groups.items():
        res = {name: score(items, ranked, TOP + KEYWORD_EXTRA if "+" in name else TOP)
               for name, ranked in orders(items).items()}
        md += [f"## {label} ({len(items)} items)", "",
               "| Retrieval | Articles kept | All gold articles kept | Gold article ranked first | Misses |", "|---|---|---|---|---|"]
        md += [f"| {name} | {r['size']} | {r['all_gold']}/{r['n']} | {r['gold_first']}/{r['n']} | {', '.join(r['misses']) or 'none'} |"
               for name, r in res.items()]
        md.append("")
    (E.EVAL / "hybrid_ablation_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
