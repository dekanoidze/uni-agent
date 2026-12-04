"""Offline retrieval comparison: dense only vs keyword (character 4-gram TF-IDF) only vs both fused (RRF).

Run: python -m uniagent.hybrid_ablation   -> eval/hybrid_ablation_report.md
No model calls. Uses the labelled dev and held-out items; the fresh set is reported separately as a post-hoc check
because it was already used for the final score.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from uniagent import retrieve as R
from uniagent.chunk_ablation import heldout_items
from uniagent.retrieval_ablation import labelled_items

EVAL = Path(__file__).resolve().parents[2] / "eval"
TOP = 5


def fresh_items() -> list[dict]:
    items = []
    for name, key in [("fresh_claims.jsonl", "claim"), ("fresh_scenarios.jsonl", "situation"),
                      ("fresh_questions.jsonl", "question")]:
        for line in (EVAL / name).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("gold") and r.get("answerable", True):
                items.append({"set": "fresh", "id": r["id"], "text": r[key], "gold": r["gold"]})
    return items


def orders(items: list[dict]) -> dict[str, list[list[int]]]:
    numbers, doc = R._passage_vectors()
    qv = R._encoder().encode([i["text"] for i in items], normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    out: dict[str, list[list[int]]] = {"dense": [], "keyword": [], "hybrid": [], "dense + 2 keyword": [], "dense + 2 more dense": []}
    for it, q in zip(items, qv):
        dense, lex = doc @ q, R.lexical_scores(it["text"])
        d = [numbers[i] for i in np.argsort(-dense)]
        k = [numbers[i] for i in np.argsort(-lex)]
        out["dense"].append(d)
        out["keyword"].append(k)
        out["hybrid"].append([numbers[i] for i in R.fused_order(dense, lex)])
        out["dense + 2 keyword"].append(d[:TOP] + [n for n in k if n not in d[:TOP]][:2])
        out["dense + 2 more dense"].append(d)
    return out


def score(items: list[dict], ranked: list[list[int]], size: int) -> dict:
    allk = sum(set(it["gold"]) <= set(r[:size]) for it, r in zip(items, ranked))
    any1 = sum(r[0] in it["gold"] for it, r in zip(items, ranked))
    misses = [it["id"] for it, r in zip(items, ranked) if not set(it["gold"]) <= set(r[:size])]
    return {"all_gold": allk, "gold_first": any1, "n": len(items), "misses": misses, "size": size}


def main() -> None:
    groups = {"dev + held-out": [dict(i, set="dev") for i in labelled_items()] + heldout_items(),
              "fresh (post-hoc, already used)": fresh_items()}
    md = ["# Hybrid retrieval ablation", "",
          f"Dense = BGE-M3 cosine; keyword = character {R.NGRAM}-gram TF-IDF; hybrid = reciprocal rank fusion "
          f"(k = {R.RRF_K}); \"dense + 2 keyword\" = dense top {TOP} plus the best {R.KEYWORD_EXTRA} keyword hits not already in "
          f"it (what UNIAGENT_RETRIEVAL=hybrid does); \"dense + 2 more dense\" is the control with the same context size. "
          "Main query only (no planned queries), whole articles. No model calls.", ""]
    for label, items in groups.items():
        res = {name: score(items, ranked, TOP + 2 if "+" in name else TOP) for name, ranked in orders(items).items()}
        md += [f"## {label} ({len(items)} items)", "",
               "| Retrieval | Articles kept | All gold articles kept | Gold article ranked first | Misses |", "|---|---|---|---|---|"]
        md += [f"| {name} | {r['size']} | {r['all_gold']}/{r['n']} | {r['gold_first']}/{r['n']} | {', '.join(r['misses']) or 'none'} |"
               for name, r in res.items()]
        md.append("")
    (EVAL / "hybrid_ablation_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
