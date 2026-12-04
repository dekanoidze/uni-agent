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


# --------------------------------------------------------------------------- lexical search (opt-in hybrid)
# UNIAGENT_RETRIEVAL=hybrid: the dense top-k is kept and the best keyword hits not already in it are added.
# (Rank fusion was also tested and lost dense hits; see eval/hybrid_ablation_report.md.)
# Keywords are character 4-grams inside words, so Georgian inflections ("ვადა", "ვადის") still share most features.
NGRAM = 4
RRF_K = 60  # the usual constant from the reciprocal rank fusion paper; not tuned here
KEYWORD_EXTRA = 2


def retrieval_mode() -> str:
    return os.getenv("UNIAGENT_RETRIEVAL", "dense").strip().lower()


def _ngrams(text: str) -> list[str]:
    grams: list[str] = []
    for w in re.findall(r"\w+", text.lower()):
        w = f" {w} "
        grams += [w[i:i + NGRAM] for i in range(max(1, len(w) - NGRAM + 1))]
    return grams


@lru_cache(maxsize=1)
def _lexical_index() -> tuple[tuple[int, ...], list[dict[str, float]], dict[str, float]]:
    """TF-IDF vectors (sublinear tf, L2-normalised) over the same article chunks the dense index uses."""
    chunks = article_chunks(load_articles())
    counts = []
    for c in chunks:
        tf: dict[str, int] = {}
        for g in _ngrams(c["text"]):
            tf[g] = tf.get(g, 0) + 1
        counts.append(tf)
    n = len(counts)
    df: dict[str, int] = {}
    for tf in counts:
        for g in tf:
            df[g] = df.get(g, 0) + 1
    idf = {g: float(np.log((1 + n) / (1 + d)) + 1) for g, d in df.items()}
    vecs = []
    for tf in counts:
        v = {g: (1 + np.log(c)) * idf[g] for g, c in tf.items()}
        norm = float(np.sqrt(sum(x * x for x in v.values()))) or 1.0
        vecs.append({g: x / norm for g, x in v.items()})
    return tuple(c["article"] for c in chunks), vecs, idf


def lexical_scores(question: str) -> np.ndarray:
    _, vecs, idf = _lexical_index()
    q: dict[str, float] = {}
    for g in _ngrams(question):
        if g in idf:
            q[g] = q.get(g, 0) + 1
    qv = {g: (1 + np.log(c)) * idf[g] for g, c in q.items()}
    norm = float(np.sqrt(sum(x * x for x in qv.values()))) or 1.0
    return np.array([sum(w * v.get(g, 0.0) for g, w in qv.items()) / norm for v in vecs])


def fused_order(dense: np.ndarray, lexical: np.ndarray) -> np.ndarray:
    """Indices ranked by reciprocal rank fusion of two score arrays (higher score = better)."""
    rank_d = np.empty(len(dense), dtype=int)
    rank_d[np.argsort(-dense)] = np.arange(len(dense))
    rank_l = np.empty(len(lexical), dtype=int)
    rank_l[np.argsort(-lexical)] = np.arange(len(lexical))
    fused = 1.0 / (RRF_K + 1 + rank_d) + 1.0 / (RRF_K + 1 + rank_l)
    return np.argsort(-fused, kind="stable")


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
    if chunking_mode() == "window":
        return _retrieve_windows(question, top_k, extra_queries, max_extra, max_total)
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
    if retrieval_mode() == "hybrid":
        added = 0
        for i in np.argsort(-lexical_scores(question)):
            if added == KEYWORD_EXTRA:
                break
            if numbers[i] not in chosen:
                chosen[numbers[i]] = "keyword search"
                added += 1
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


# --------------------------------------------------------------------------- sentence-window chunking (opt-in)
# UNIAGENT_CHUNKING=window: search over small overlapping chunks, then give the model only the matched chunks and their
# neighbours (merged sentence ranges of the same article) instead of whole articles. Default "article" = unchanged.
CHUNK_SIZE = int(os.getenv("UNIAGENT_CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("UNIAGENT_CHUNK_OVERLAP", "100"))


def chunking_mode() -> str:
    return os.getenv("UNIAGENT_CHUNKING", "article").strip().lower()


def _split_sentences(text: str) -> list[str]:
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


def chunk_spans(text: str, size: int, overlap: int) -> tuple[list[str], list[tuple[int, int]]]:
    """Sentences of the article and chunk spans (start, end) over them: sentences packed up to `size` characters,
    the next chunk repeats trailing sentences worth up to `overlap` characters."""
    sents = [s for raw in _split_sentences(text) for s in _split_long(raw, size)]
    spans: list[tuple[int, int]] = []
    cur: list[int] = []
    for i, s in enumerate(sents):
        if cur and sum(len(sents[j]) + 1 for j in cur) + len(s) > size:
            spans.append((cur[0], cur[-1] + 1))
            keep, total = [], 0
            for j in reversed(cur):
                if total + len(sents[j]) > overlap:
                    break
                keep.insert(0, j)
                total += len(sents[j]) + 1
            cur = keep
        cur.append(i)
    if cur and (not spans or (cur[0], cur[-1] + 1) != spans[-1]):
        spans.append((cur[0], cur[-1] + 1))
    return sents, spans


@lru_cache(maxsize=1)
def _chunk_index() -> tuple[list[dict], np.ndarray]:
    chunks: list[dict] = []
    for a in load_articles():
        sents, spans = chunk_spans(a["text"], CHUNK_SIZE, CHUNK_OVERLAP)
        for k, (s0, s1) in enumerate(spans):
            body = " ".join(sents[s0:s1])
            chunks.append({"article": a["number"], "k": k, "span": (s0, s1), "sents": sents,
                           "text": f"მუხლი {a['number']}. {a['title']}\n{body}"})
    enc = _encoder()
    dtype = str(next(enc.parameters()).dtype)
    key = hashlib.sha256("\0".join([MODEL_NAME, dtype, str(enc.max_seq_length), "chunks",
                                    *[c["text"] for c in chunks]]).encode("utf-8")).hexdigest()[:20]
    path = EMBED_CACHE / f"{key}.npy"
    if path.exists():
        return chunks, np.load(path)
    vecs = np.asarray(enc.encode([c["text"] for c in chunks], normalize_embeddings=True, batch_size=8, show_progress_bar=False))
    EMBED_CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, vecs)
    return chunks, vecs


def _window_text(chunks: list[dict], members: list[int], picked: set[int]) -> str:
    """Merge the picked chunks and their neighbours (same article) into sentence ranges, in article order."""
    want: set[int] = set()
    for pos in picked:
        for p in (pos - 1, pos, pos + 1):
            if 0 <= p < len(members):
                want.add(p)
    sents = chunks[members[0]]["sents"]
    keep: set[int] = set()
    for p in want:
        s0, s1 = chunks[members[p]]["span"]
        keep.update(range(s0, s1))
    out, prev = [], None
    for i in sorted(keep):
        if prev is not None and i != prev + 1:
            out.append("[…]")
        out.append(sents[i])
        prev = i
    return " ".join(out)


def _retrieve_windows(question: str, top_k: int, extra_queries, max_extra: int, max_total: int) -> list[dict]:
    chunks, vecs = _chunk_index()
    by_num = {a["number"]: a for a in load_articles()}
    members_of: dict[int, list[int]] = {}
    for ci, c in enumerate(chunks):
        members_of.setdefault(c["article"], []).append(ci)
    queries = [question, *extra_queries]
    q_vecs = _encoder().encode(queries, normalize_embeddings=True, show_progress_bar=False)
    s_main = vecs @ q_vecs[0]
    best_score = {n: float(max(s_main[i] for i in ids)) for n, ids in members_of.items()}

    chosen: dict[int, str] = {}
    picked: dict[int, set[int]] = {}

    def pick(ci: int, via: str) -> None:
        n = chunks[ci]["article"]
        chosen.setdefault(n, via)
        picked.setdefault(n, set()).add(chunks[ci]["k"])

    def best_chunk_of(n: int, scores) -> int:
        return max(members_of[n], key=lambda i: scores[i])

    for n in named_articles(question):
        pick(best_chunk_of(n, s_main), "named in question")
    for ci in np.argsort(-s_main)[:top_k]:
        pick(int(ci), "search")
    for qv in q_vecs[1:]:
        s = vecs @ qv
        for ci in np.argsort(-s)[:3]:
            pick(int(ci), "search (planned topic)")
    ordered = list(chosen)
    refs = reference_map()
    extra_pool: dict[int, int] = {}
    for n in ordered[:2]:
        for r in refs.get(n, []):
            if r not in chosen:
                extra_pool.setdefault(r, n)
    for r in sorted(extra_pool, key=lambda r: -best_score[r])[:max_extra]:
        pick(best_chunk_of(r, s_main), f"cross-reference of article {extra_pool[r]}")
    ordered = list(chosen)[:max_total]
    return [
        {
            "article_number": n,
            "title": by_num[n]["title"],
            "text": _window_text(chunks, members_of[n], picked[n]),
            "score": best_score[n],
            "via": chosen[n],
        }
        for n in ordered
    ]
