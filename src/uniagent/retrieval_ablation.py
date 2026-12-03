"""Offline retrieval experiments (no API calls).

A. Does adding the chapter title to the embedded text help?  (title-only vs title+chapter)
B. Does cross-reference expansion / named-article detection put more gold articles in the context?

Run: python -m uniagent.retrieval_ablation   -> eval/retrieval_ablation_report.md
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from uniagent import retrieve as R

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"


def _load(name: str) -> list[dict]:
    return [json.loads(x) for x in (EVAL / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def labelled_items() -> list[dict]:
    items = []
    for r in _load("questions.jsonl"):
        if r["answerable"]:
            items.append({"set": "questions", "id": r["id"], "text": r["question"], "gold": r["gold"]})
    for r in _load("hard_questions.jsonl"):
        if r["answerable"] and r["gold"]:
            items.append({"set": "hard", "id": r["id"], "text": r["question"], "gold": r["gold"]})
    for r in _load("claims.jsonl"):
        if r["gold"]:
            items.append({"set": "claims", "id": r["id"], "text": r["claim"], "gold": r["gold"]})
    for r in _load("scenarios.jsonl"):
        items.append({"set": "situations", "id": r["id"], "text": r["situation"], "gold": r["gold"]})
    return items


def _ranks(items: list[dict], with_chapter: bool) -> list[list[int]]:
    arts = R.load_articles()
    numbers = [a["number"] for a in arts]
    texts = [c["text"] for c in R.article_chunks(arts, with_chapter=with_chapter)]
    enc = R._encoder()
    doc = np.asarray(enc.encode(texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False))
    qv = enc.encode([i["text"] for i in items], normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    out = []
    for it, q in zip(items, qv):
        order = [numbers[i] for i in np.argsort(-(doc @ q))]
        out.append([order.index(g) + 1 for g in it["gold"]])
    return out


def _metrics(ranks: list[list[int]]) -> dict:
    n = len(ranks)
    best = [min(r) for r in ranks]
    worst = [max(r) for r in ranks]
    return {
        "n": n,
        "hit@1": sum(b <= 1 for b in best) / n,
        "hit@3": sum(b <= 3 for b in best) / n,
        "hit@5": sum(b <= 5 for b in best) / n,
        "all gold in top 5": sum(w <= 5 for w in worst) / n,
        "MRR": sum(1 / b for b in best) / n,
    }


def main() -> None:
    items = labelled_items()
    base = _ranks(items, with_chapter=False)
    chap = _ranks(items, with_chapter=True)
    md = ["# Retrieval ablation (offline)", "", f"Items with a gold article: {len(items)} "
          "(questions, hard questions, claims, situations). Search text = the raw item text, no planning step.", "",
          "## A. Chapter title in the embedded text", "",
          "| Variant | hit@1 | hit@3 | hit@5 | all gold in top 5 | MRR |", "|---|---|---|---|---|---|"]
    for name, rk in (("title only (current)", base), ("title + chapter", chap)):
        m = _metrics(rk)
        md.append(f"| {name} | {m['hit@1']:.1%} | {m['hit@3']:.1%} | {m['hit@5']:.1%} | {m['all gold in top 5']:.1%} | {m['MRR']:.3f} |")
    changed = [(it["id"], b, c) for it, b, c in zip(items, base, chap) if min(b) != min(c)]
    md += ["", f"Items whose best gold rank changed: {len(changed)}"]
    md += [f"- {i}: best rank {min(b)} -> {min(c)}" for i, b, c in changed]

    md += ["", "## B. Context assembly (top 5 search vs search + named articles + cross-references)", "",
           "| Context | all gold articles present | any gold present |", "|---|---|---|"]
    plain_all = plain_any = ctx_all = ctx_any = 0
    gains = []
    for it in items:
        gold = set(it["gold"])
        plain = {h["article_number"] for h in R.retrieve(it["text"], top_k=5)}
        ctx_hits = R.retrieve_with_context(it["text"], top_k=5)
        ctx = {h["article_number"] for h in ctx_hits}
        plain_all += gold <= plain
        plain_any += bool(gold & plain)
        ctx_all += gold <= ctx
        ctx_any += bool(gold & ctx)
        if (gold <= ctx) and not (gold <= plain):
            gains.append(f"{it['id']} (gold {sorted(gold)}; added {[h['article_number'] for h in ctx_hits if h['via'] != 'search']})")
    n = len(items)
    md.append(f"| plain top 5 | {plain_all}/{n} | {plain_any}/{n} |")
    md.append(f"| with context helpers | {ctx_all}/{n} | {ctx_any}/{n} |")
    md += ["", "Newly complete thanks to the helpers:"] + ([f"- {g}" for g in gains] or ["- none on these items"])
    (EVAL / "retrieval_ablation_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
