"""Retrieval spike: which local embedding model and chunking finds the right article in Georgian?

Run:  python -m uniagent.retrieval_eval
Writes: eval/retrieval_report.md  (and caches embeddings in .cache/)

No LLM and no API key is used. Metrics (answerable questions only):
  recall@k  = a gold article is among the top k distinct articles
  MRR       = mean reciprocal rank of the first gold article
Refusal signal: can the top-1 similarity score separate answerable from unanswerable
questions? (AUROC; 0.5 = no signal, 1.0 = perfect)
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from uniagent import ingest

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "eval" / "questions.jsonl"
REPORT = ROOT / "eval" / "retrieval_report.md"
CACHE = ROOT / ".cache" / "embeddings"

E5_TASK = "Given a Georgian question about the Constitution, retrieve the article that answers it"


@dataclass(frozen=True)
class ModelSpec:
    key: str
    hf_name: str
    max_seq: int
    query_prefix: str = ""
    passage_prefix: str = ""


MODELS = {
    "bge-m3": ModelSpec("bge-m3", "BAAI/bge-m3", max_seq=1024),
    "e5-large-instruct": ModelSpec(
        "e5-large-instruct",
        "intfloat/multilingual-e5-large-instruct",
        max_seq=512,
        query_prefix=f"Instruct: {E5_TASK}\nQuery: ",
    ),
}


def load_questions() -> list[dict]:
    return [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]


def build_chunks(articles: list[dict], granularity: str) -> list[dict]:
    chunks = []
    for a in articles:
        head = f"მუხლი {a['number']}. {a['title']}"
        if granularity == "article":
            chunks.append({"article": a["number"], "text": f"{head}\n{a['text']}"})
        elif granularity == "paragraph":
            for p in a["paragraphs"]:
                label = f"{p['n']}. " if p["n"] is not None else ""
                chunks.append({"article": a["number"], "text": f"{head}\n{label}{p['text']}"})
        else:
            raise ValueError(granularity)
    return chunks


def _digest(parts: list[str]) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()[:16]


def encode_cached(model, spec: ModelSpec, texts: list[str], kind: str) -> np.ndarray:
    CACHE.mkdir(parents=True, exist_ok=True)
    prefix = spec.query_prefix if kind == "query" else spec.passage_prefix
    texts = [prefix + t for t in texts]
    path = CACHE / f"{spec.key}-{kind}-{_digest(texts)}.npy"
    if path.exists():
        return np.load(path)
    vecs = model.encode(texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    np.save(path, vecs)
    return vecs


def rank_articles(sim_row: np.ndarray, chunks: list[dict]) -> list[tuple[int, float]]:
    best: dict[int, float] = {}
    for s, c in zip(sim_row, chunks):
        a = c["article"]
        if s > best.get(a, -1.0):
            best[a] = float(s)
    return sorted(best.items(), key=lambda kv: kv[1], reverse=True)


def auroc(pos: list[float], neg: list[float]) -> float:
    """Probability that a random answerable question outscores a random unanswerable one."""
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def evaluate(model, spec: ModelSpec, articles: list[dict], questions: list[dict], granularity: str) -> dict:
    chunks = build_chunks(articles, granularity)
    tok = model.tokenizer
    lens = [len(tok(c["text"], add_special_tokens=True)["input_ids"]) for c in chunks]
    truncated = sum(l > spec.max_seq for l in lens)

    doc_vecs = encode_cached(model, spec, [c["text"] for c in chunks], "passage")
    q_vecs = encode_cached(model, spec, [q["question"] for q in questions], "query")
    sims = q_vecs @ doc_vecs.T

    ranks, top1_ans, top1_unans, misses = [], [], [], []
    for q, row in zip(questions, sims):
        ranked = rank_articles(row, chunks)
        if q["answerable"]:
            order = [a for a, _ in ranked]
            r = min(order.index(g) + 1 for g in q["gold"])
            ranks.append(r)
            top1_ans.append(ranked[0][1])
            if r > 1:
                misses.append((q["id"], q["question"], q["gold"], [a for a, _ in ranked[:3]]))
        else:
            top1_unans.append(ranked[0][1])

    n = len(ranks)
    return {
        "model": spec.key,
        "granularity": granularity,
        "chunks": len(chunks),
        "max_tokens": max(lens),
        "truncated_chunks": truncated,
        "recall@1": sum(r <= 1 for r in ranks) / n,
        "recall@3": sum(r <= 3 for r in ranks) / n,
        "recall@5": sum(r <= 5 for r in ranks) / n,
        "mrr": float(np.mean([1 / r for r in ranks])),
        "refusal_auroc": auroc(top1_ans, top1_unans),
        "top1_answerable_mean": float(np.mean(top1_ans)),
        "top1_unanswerable_mean": float(np.mean(top1_unans)),
        "misses": misses,
    }


def main(model_keys: list[str] | None = None) -> None:
    from sentence_transformers import SentenceTransformer

    keys = model_keys or list(MODELS)
    articles = ingest.build()["articles"]
    questions = load_questions()
    results = []
    for key in keys:
        spec = MODELS[key]
        t0 = time.time()
        print(f"loading {spec.hf_name} ...", flush=True)
        import torch

        use_gpu = torch.cuda.is_available()
        model = SentenceTransformer(
            spec.hf_name,
            device="cuda" if use_gpu else "cpu",
            model_kwargs={"dtype": torch.float16 if use_gpu else torch.float32},
        )
        print(f"  device: {'cuda' if use_gpu else 'cpu'}", flush=True)
        model.max_seq_length = spec.max_seq
        for gran in ("article", "paragraph"):
            res = evaluate(model, spec, articles, questions, gran)
            res["seconds_total_so_far"] = round(time.time() - t0, 1)
            results.append(res)
            print(
                f"{key:18} {gran:9} R@1={res['recall@1']:.2f} R@3={res['recall@3']:.2f} "
                f"R@5={res['recall@5']:.2f} MRR={res['mrr']:.2f} AUROC={res['refusal_auroc']:.2f} "
                f"truncated={res['truncated_chunks']}/{res['chunks']}",
                flush=True,
            )
        del model

    # A run on a subset of models must not replace the full comparison report.
    path = REPORT if set(keys) == set(MODELS) else REPORT.with_name(f"retrieval_report_{'_'.join(keys)}.md")
    write_report(results, n_ans=sum(q["answerable"] for q in questions), n_unans=sum(not q["answerable"] for q in questions),
                 path=path)


def write_report(results: list[dict], n_ans: int, n_unans: int, path: Path = REPORT) -> None:
    lines = [
        "# Retrieval spike report",
        "",
        f"Questions: {n_ans} answerable, {n_unans} unanswerable (eval/questions.jsonl). Local embeddings (CPU/CUDA), no LLM.",
        "Question author: written by the assistant and label-checked by tests; the user should review the Georgian wording.",
        "",
        "| model | chunks | recall@1 | recall@3 | recall@5 | MRR | refusal AUROC | truncated chunks | longest chunk (tokens) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['model']} / {r['granularity']} | {r['chunks']} | {r['recall@1']:.2f} | {r['recall@3']:.2f} | "
            f"{r['recall@5']:.2f} | {r['mrr']:.2f} | {r['refusal_auroc']:.2f} | "
            f"{r['truncated_chunks']} | {r['max_tokens']} |"
        )
    lines += ["", "## Questions where the gold article was not ranked first", ""]
    for r in results:
        lines.append(f"### {r['model']} / {r['granularity']}")
        if not r["misses"]:
            lines.append("none")
        for qid, question, gold, top3 in r["misses"]:
            lines.append(f"- {qid} gold={gold} top3={top3} | {question}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
