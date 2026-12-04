"""Article-level retrieval with BGE-M3 over the Constitution corpus."""

from __future__ import annotations

import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ARTICLES_PATH = ROOT / "data" / "processed" / "articles.json"
MODEL_NAME = "BAAI/bge-m3"


def load_articles() -> list[dict]:
    data = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    return data["articles"]


# Whether the chapter title is part of the embedded text (decided by eval/retrieval_ablation_report.md).
WITH_CHAPTER = False


def article_chunks(articles: list[dict], with_chapter: bool | None = None) -> list[dict]:
    if with_chapter is None:
        with_chapter = WITH_CHAPTER
    out = []
    for a in articles:
        head = f"მუხლი {a['number']}. {a['title']}"
        if with_chapter:
            head = f"თავი {a['chapter_number']}. {a['chapter_title']} | {head}"
        out.append({"article": a["number"], "text": f"{head}\n{a['text']}"})
    return out


@lru_cache(maxsize=1)
def _encoder():
    from sentence_transformers import SentenceTransformer

    import torch

    # UNIAGENT_DEVICE=cpu forces the CPU, e.g. when another program is using the small 4 GB GPU.
    use_gpu = torch.cuda.is_available() and os.getenv("UNIAGENT_DEVICE", "").lower() != "cpu"
    model = SentenceTransformer(
        MODEL_NAME,
        device="cuda" if use_gpu else "cpu",
        model_kwargs={"dtype": torch.float16 if use_gpu else torch.float32},
    )
    model.max_seq_length = 2048  # longest article is 906 tokens; headroom costs nothing
    return model


EMBED_CACHE = ROOT / ".cache" / "embeddings"


@lru_cache(maxsize=1)
def _passage_vectors() -> tuple[tuple[int, ...], np.ndarray]:
    """Article vectors, computed once and stored on disk (key = model + dtype + exact chunk texts)."""
    articles = tuple(a["number"] for a in load_articles())
    texts = [c["text"] for c in article_chunks(load_articles())]
    enc = _encoder()
    dtype = str(next(enc.parameters()).dtype)
    key = hashlib.sha256("\0".join([MODEL_NAME, dtype, str(enc.max_seq_length), *texts]).encode("utf-8")).hexdigest()[:20]
    path = EMBED_CACHE / f"{key}.npy"
    if path.exists():
        return articles, np.load(path)
    vecs = np.asarray(enc.encode(texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False))
    EMBED_CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, vecs)
    return articles, vecs


def retrieve(question: str, top_k: int = 3) -> list[dict]:
    """Return top-k articles with similarity scores."""
    articles, doc_vecs = _passage_vectors()
    q_vec = _encoder().encode([question], normalize_embeddings=True, show_progress_bar=False)[0]
    sims = doc_vecs @ q_vec
    order = np.argsort(-sims)[:top_k]
    chunks = article_chunks(load_articles())
    by_num = {a["number"]: a for a in load_articles()}
    out = []
    for idx in order:
        num = chunks[idx]["article"]
        out.append(
            {
                "article_number": num,
                "title": by_num[num]["title"],
                "text": by_num[num]["text"],
                "score": float(sims[idx]),
            }
        )
    return out


# --------------------------------------------------------------------------- references
# Georgian ordinals: 13-ე, 1-ლი, მე-13, or a bare number; lists like "21-ე და 26-ე მუხლებში".
_ORD = r"(?:მე-\d+|\d+(?:-(?:ე|ლი))?)"
_ORD_BEFORE_ARTICLE = re.compile(rf"((?:{_ORD}\s*(?:,|და)\s*)*{_ORD})\s*მუხლ")
_ARTICLE_THEN_NUMBER = re.compile(r"(?:მუხლ\w*|article)\s*(?:№|N|no\.?)?\s*(\d+)", re.IGNORECASE)


def _valid_numbers() -> set[int]:
    return {a["number"] for a in load_articles()}


def references_in(text: str, own_number: int | None = None) -> list[int]:
    """Articles that this article text points to ("კონსტიტუციის 46-ე მუხლით"). "ამ მუხლის" is a self-reference and ignored."""
    valid = _valid_numbers()
    found: list[int] = []
    for m in _ORD_BEFORE_ARTICLE.finditer(text):
        for n in map(int, re.findall(r"\d+", m.group(1))):
            if n in valid and n != own_number and n not in found:
                found.append(n)
    return found


def named_articles(question: str) -> list[int]:
    """Articles the user names explicitly ("მუხლი 13", "13-ე მუხლი", "Article 13"). Unknown numbers are ignored."""
    valid = _valid_numbers()
    found: list[int] = []
    for n in references_in(question):
        found.append(n)
    for m in _ARTICLE_THEN_NUMBER.finditer(question):
        n = int(m.group(1))
        if n in valid and n not in found:
            found.append(n)
    return found


@lru_cache(maxsize=1)
def reference_map() -> dict[int, list[int]]:
    """article number -> articles it cites (only articles that cite something)."""
    out = {}
    for a in load_articles():
        refs = references_in(a["text"], a["number"])
        if refs:
            out[a["number"]] = refs
    return out


def retrieve_with_context(
    question: str,
    top_k: int = 5,
    extra_queries: tuple[str, ...] | list[str] = (),
    max_extra: int = 3,
    max_total: int = 8,
) -> list[dict]:
    """Search plus two deterministic helpers.

    1. Articles the user names explicitly are put first.
    2. Articles cited by the top two results (e.g. Art. 71 lists the rights it may restrict) are added,
       ranked by similarity to the question, at most `max_extra` of them.
    Each hit carries `via` so the trace can show why it is in the context.
    """
    numbers, doc_vecs = _passage_vectors()
    by_num = {a["number"]: a for a in load_articles()}
    queries = [question, *extra_queries]
    q_vecs = _encoder().encode(queries, normalize_embeddings=True, show_progress_bar=False)
    sims_main = doc_vecs @ q_vecs[0]
    index_of = {n: i for i, n in enumerate(numbers)}

    chosen: dict[int, str] = {}
    for n in named_articles(question):
        chosen.setdefault(n, "named in question")
    for i in np.argsort(-sims_main)[:top_k]:
        chosen.setdefault(numbers[i], "search")
    for qv in q_vecs[1:]:
        for i in np.argsort(-(doc_vecs @ qv))[:3]:
            chosen.setdefault(numbers[i], "search (planned topic)")
    ordered = list(chosen)
    refs = reference_map()
    extra_pool: dict[int, int] = {}
    for n in ordered[:2]:
        for r in refs.get(n, []):
            if r not in chosen:
                extra_pool.setdefault(r, n)
    ranked_extra = sorted(extra_pool, key=lambda r: -sims_main[index_of[r]])[:max_extra]
    for r in ranked_extra:
        chosen[r] = f"cross-reference of article {extra_pool[r]}"
    ordered = list(chosen)[:max_total]
    return [
        {
            "article_number": n,
            "title": by_num[n]["title"],
            "text": by_num[n]["text"],
            "score": float(sims_main[index_of[n]]),
            "via": chosen[n],
        }
        for n in ordered
    ]

