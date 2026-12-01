"""Article-level retrieval with BGE-M3 over the Constitution corpus."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ARTICLES_PATH = ROOT / "data" / "processed" / "articles.json"
MODEL_NAME = "BAAI/bge-m3"


def load_articles() -> list[dict]:
    data = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    return data["articles"]


def article_chunks(articles: list[dict]) -> list[dict]:
    out = []
    for a in articles:
        head = f"მუხლი {a['number']}. {a['title']}"
        out.append({"article": a["number"], "text": f"{head}\n{a['text']}"})
    return out


@lru_cache(maxsize=1)
def _encoder():
    from sentence_transformers import SentenceTransformer

    import torch

    use_gpu = torch.cuda.is_available()
    model = SentenceTransformer(
        MODEL_NAME,
        device="cuda" if use_gpu else "cpu",
        model_kwargs={"dtype": torch.float16 if use_gpu else torch.float32},
    )
    model.max_seq_length = 1024
    return model


@lru_cache(maxsize=1)
def _passage_vectors() -> tuple[tuple[int, ...], np.ndarray]:
    articles = tuple(a["number"] for a in load_articles())
    chunks = article_chunks(load_articles())
    texts = [c["text"] for c in chunks]
    vecs = _encoder().encode(texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    return articles, np.asarray(vecs)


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