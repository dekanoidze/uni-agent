import numpy as np

from uniagent import retrieve as R


def test_chunk_spans_cover_all_sentences_with_overlap_and_size_limit():
    text = " ".join(f"წინადადება ნომერი {i} აქ არის." for i in range(30))
    sents, spans = R.chunk_spans(text, 120, 40)
    assert spans[0][0] == 0 and spans[-1][1] == len(sents)
    covered = set()
    for s0, s1 in spans:
        covered.update(range(s0, s1))
        assert len(" ".join(sents[s0:s1])) <= 120
    assert covered == set(range(len(sents)))
    assert any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1))  # consecutive chunks overlap


def test_window_text_merges_neighbours_without_repeating_overlap_and_marks_gaps():
    text = " ".join(f"წინადადება ნომერი {i} აქ არის." for i in range(40))
    sents, spans = R.chunk_spans(text, 120, 40)
    chunks = [{"article": 1, "k": k, "span": sp, "sents": sents} for k, sp in enumerate(spans)]
    members = list(range(len(chunks)))
    near = R._window_text(chunks, members, {2})
    assert all(near.count(s) == 1 for s in sents if s in near)
    far = R._window_text(chunks, members, {0, len(chunks) - 1})
    assert "[…]" in far


def test_keyword_scores_match_inflected_word_forms():
    arts = R.load_articles()
    scores = R.lexical_scores("დემოკრატიული რესპუბლიკის ხალხის ძალაუფლება")
    assert arts[int(scores.argmax())]["number"] == 3


def test_hybrid_keeps_dense_top_k_and_adds_keyword_hits(monkeypatch):
    numbers = tuple(range(1, 11))
    vecs = np.eye(10)

    class Enc:
        def encode(self, texts, **kw):
            return np.array([vecs[0] + 0.5 * vecs[1] + 0.4 * vecs[2] for _ in texts])

    monkeypatch.setattr(R, "_passage_vectors", lambda: (numbers, vecs))
    monkeypatch.setattr(R, "_encoder", lambda: Enc())
    monkeypatch.setattr(R, "load_articles", lambda: [{"number": n, "title": "t", "text": "x"} for n in numbers])
    monkeypatch.setattr(R, "reference_map", lambda: {})
    monkeypatch.setattr(R, "named_articles", lambda q: [])
    monkeypatch.setattr(R, "lexical_scores", lambda q: np.array([9, 0, 0, 0, 0, 0, 0, 0, 5, 7]))

    monkeypatch.setenv("UNIAGENT_RETRIEVAL", "dense")
    dense = [h["article_number"] for h in R.retrieve_with_context("q", top_k=3)]
    monkeypatch.setenv("UNIAGENT_RETRIEVAL", "hybrid")
    hits = R.retrieve_with_context("q", top_k=3)
    assert [h["article_number"] for h in hits][:3] == dense == [1, 2, 3]
    assert [(h["article_number"], h["via"]) for h in hits[3:]] == [(10, "keyword search"), (9, "keyword search")]


def test_every_window_sentence_comes_from_the_article():
    arts = R.load_articles()
    for a in arts:
        sents, spans = R.chunk_spans(a["text"], 500, 100)
        norm = " ".join(a["text"].split())
        assert all(" ".join(s.split()) in norm for s in sents)
        assert spans and spans[-1][1] == len(sents)
