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


def test_every_window_sentence_comes_from_the_article():
    arts = R.load_articles()
    for a in arts:
        sents, spans = R.chunk_spans(a["text"], 500, 100)
        norm = " ".join(a["text"].split())
        assert all(" ".join(s.split()) in norm for s in sents)
        assert spans and spans[-1][1] == len(sents)
