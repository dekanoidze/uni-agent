"""Offline experiment (no API calls): article-level chunks vs smaller overlapping chunks (classic RAG chunking).

Variants
  A      current: one chunk per article (78)
  PARA   one chunk per constitutional paragraph (318), for reference
  S<n>/<o>  sentence-aligned sliding windows of about n characters with o characters of overlap; never cross an
         article boundary; every chunk starts with the article number and title.

Three ways of giving the model context after the search:
  parent   the whole article of each of the top 5 distinct parent articles (nothing is lost)
  window   the 5 best chunks plus the neighbour chunk before and after each (same article only)
  chunks   only the 5 best chunks

Retrieval quality is measured the same way for all variants: does the gold article show up?
Items: all labelled items in the dev sets and the frozen held-out sets. Nothing is tuned here.

Run: python -m uniagent.chunk_ablation   -> eval/chunk_ablation_report.md
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from uniagent import retrieve as R
from uniagent.retrieval_ablation import labelled_items
from uniagent.stats import fmt_rate

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"
K = 5
CONFIGS = [(250, 50), (300, 60), (350, 70), (400, 80), (500, 100), (600, 120), (800, 160)]


def _jsonl(name: str) -> list[dict]:
    return [json.loads(x) for x in (EVAL / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def heldout_items() -> list[dict]:
    items = []
    for r in _jsonl("heldout_claims.jsonl"):
        if r["gold"]:
            items.append({"set": "heldout", "id": r["id"], "text": r["claim"], "gold": r["gold"]})
    for r in _jsonl("heldout_scenarios.jsonl"):
        items.append({"set": "heldout", "id": r["id"], "text": r["situation"], "gold": r["gold"]})
    for r in _jsonl("heldout_questions.jsonl"):
        if r["answerable"] and r["gold"]:
            items.append({"set": "heldout", "id": r["id"], "text": r["question"], "gold": r["gold"]})
    return items


def _sentences(text: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", text) if p.strip()]
    return parts or [text]


def _split_long(sentence: str, size: int) -> list[str]:
    if len(sentence) <= size:
        return [sentence]
    out, cur = [], ""
    for w in sentence.split():
        if cur and len(cur) + 1 + len(w) > size:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + ([cur] if cur else [])


def sliding_chunks(text: str, size: int, overlap: int) -> list[str]:
    """Pack whole sentences up to `size` characters; the next chunk repeats trailing sentences worth up to `overlap`."""
    sents = [s for raw in _sentences(text) for s in _split_long(raw, size)]
    chunks, cur = [], []
    for s in sents:
        if cur and len(" ".join(cur)) + 1 + len(s) > size:
            chunks.append(" ".join(cur))
            keep, total = [], 0
            for prev in reversed(cur):
                if total + len(prev) > overlap:
                    break
                keep.insert(0, prev)
                total += len(prev) + 1
            cur = keep
        cur.append(s)
    if cur and (not chunks or " ".join(cur) != chunks[-1]):
        chunks.append(" ".join(cur))
    return chunks


def _encode(enc, texts: list[str]) -> np.ndarray:
    return np.asarray(enc.encode(texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False))


def _dedup(seq: list[int]) -> list[int]:
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def build_variants(arts: list[dict]) -> dict[str, list[dict]]:
    """name -> list of chunks {article, text (embedded), body (plain text sent to the model), idx (position in article)}"""
    out: dict[str, list[dict]] = {}
    out["A"] = [{"article": a["number"], "text": f"მუხლი {a['number']}. {a['title']}\n{a['text']}", "body": a["text"], "idx": 0} for a in arts]
    para = []
    for a in arts:
        for i, p in enumerate(a["paragraphs"]):
            para.append({"article": a["number"], "text": f"მუხლი {a['number']}. {a['title']}\n{p['text']}", "body": p["text"], "idx": i})
    out["PARA"] = para
    for size, ov in CONFIGS:
        rows = []
        for a in arts:
            for i, body in enumerate(sliding_chunks(a["text"], size, ov)):
                rows.append({"article": a["number"], "text": f"მუხლი {a['number']}. {a['title']}\n{body}", "body": body, "idx": i})
        out[f"S{size}/{ov}"] = rows
    return out


def main() -> None:
    items = [dict(i, set="dev") for i in labelled_items()] + heldout_items()
    arts = R.load_articles()
    text_of = {a["number"]: a["text"] for a in arts}
    enc = R._encoder()
    q_vecs = _encode(enc, [i["text"] for i in items])
    golds = [set(i["gold"]) for i in items]
    held = [i for i, it in enumerate(items) if it["set"] == "heldout"]
    variants = build_variants(arts)

    results: dict[str, dict] = {}
    for name, chunks in variants.items():
        vecs = _encode(enc, [c["text"] for c in chunks])
        owners = [c["article"] for c in chunks]
        by_article: dict[int, list[int]] = {}
        for ci, c in enumerate(chunks):
            by_article.setdefault(c["article"], []).append(ci)
        per_item = []
        for q, g in zip(q_vecs, golds):
            s = vecs @ q
            order = np.argsort(-s)
            # parent delivery: rank articles by their best chunk
            art_rank = _dedup([owners[i] for i in order])
            # chunk delivery: the 5 best chunks
            top = [int(i) for i in order[:K]]
            chunk_arts = [owners[i] for i in top]
            chars_chunks = sum(len(chunks[i]["body"]) for i in top)
            win = set()
            for i in top:
                a = owners[i]
                members = by_article[a]
                pos = members.index(i)
                for p in (pos - 1, pos, pos + 1):
                    if 0 <= p < len(members):
                        win.add(members[p])
            chars_window = sum(len(chunks[i]["body"]) for i in win)
            mrr_pos = next((j + 1 for j, a in enumerate(art_rank) if a in g), None)
            per_item.append({
                "p_any1": bool(g & set(art_rank[:1])), "p_any3": bool(g & set(art_rank[:3])), "p_any5": bool(g & set(art_rank[:K])),
                "p_all5": g <= set(art_rank[:K]), "mrr": 1 / mrr_pos if mrr_pos else 0.0,
                "p_chars": sum(len(text_of[a]) for a in art_rank[:K]),
                "c_any5": bool(g & set(chunk_arts)), "c_all5": g <= set(chunk_arts),
                "c_chars": chars_chunks, "w_chars": chars_window,
            })
        lens = [len(c["body"]) for c in chunks]
        results[name] = {"n_chunks": len(chunks), "avg_len": sum(lens) / len(lens), "rows": per_item}

    def agg(rows, key):
        return sum(r[key] for r in rows)

    def table(idxs: list[int], title: str) -> list[str]:
        n = len(idxs)
        md = [f"## {title} (n={n})", "",
              "| Variant | chunks | avg chunk chars | parent: any@1 | parent: any@5 | parent: all gold in top 5 | parent: MRR | parent: chars sent | "
              "chunks only: all gold | chunks only: chars | chunk+neighbours: chars |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for name, res in results.items():
            rows = [res["rows"][i] for i in idxs]
            label = {"A": "A (current, whole article)", "PARA": "PARA (paragraphs)"}.get(name, name)
            md.append(
                f"| {label} | {res['n_chunks']} | {res['avg_len']:.0f} | {agg(rows, 'p_any1') / n:.1%} | {agg(rows, 'p_any5')}/{n} | "
                f"{fmt_rate(agg(rows, 'p_all5'), n)} | {agg(rows, 'mrr') / n:.3f} | {agg(rows, 'p_chars') / n:.0f} | "
                f"{agg(rows, 'c_all5')}/{n} | {agg(rows, 'c_chars') / n:.0f} | {agg(rows, 'w_chars') / n:.0f} |")
        return md + [""]

    allix = list(range(len(items)))
    md = ["# Chunking ablation (offline, no API)", "",
          f"{len(items)} items with a gold article (dev {len(items) - len(held)}, held-out {len(held)}). Search text = raw item text, "
          f"no planning step, top {K}. Sliding chunks are sentence-aligned windows of about N characters with O characters of overlap, "
          "labelled S<N>/<O>; each embedded chunk starts with the article number and title.", "",
          "`parent` = the model gets the whole article of the top-5 distinct articles (no context lost). `chunks only` = the model "
          "gets only the 5 best chunks. `chunk+neighbours` = the 5 best chunks plus the chunk before and after each (characters "
          "counted once per chunk, so overlap is counted twice).", ""]
    md += table(allix, "All items") + table(held, "Held-out items only")
    base = results["A"]["rows"]
    md += ["## Items where A and a variant differ (parent delivery, all gold in top 5)", ""]
    for name, res in results.items():
        if name == "A":
            continue
        gain = [items[i]["id"] for i in allix if res["rows"][i]["p_all5"] and not base[i]["p_all5"]]
        lose = [items[i]["id"] for i in allix if base[i]["p_all5"] and not res["rows"][i]["p_all5"]]
        md.append(f"- {name}: gains {len(gain)} {gain}; loses {len(lose)} {lose}")
    (EVAL / "chunk_ablation_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
