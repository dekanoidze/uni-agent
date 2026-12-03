"""Cross-reference parsing and explicit article detection (pure functions, no model)."""

import pytest

from uniagent.retrieve import named_articles, reference_map, references_in


def test_reference_map_matches_manual_reading_of_the_constitution():
    # Checked by hand against the corpus: only these articles cite another article.
    assert reference_map() == {
        46: [19],
        66: [46],
        68: [69],
        71: [13, 14, 15, 17, 18, 19, 21, 26],
        77: [46],
    }


def test_self_references_are_ignored():
    assert references_in("ამ მუხლის მე-2 პუნქტით დადგენილ ვადაში") == []


@pytest.mark.parametrize(
    "question, expected",
    [
        ("რას ამბობს მუხლი 13?", [13]),
        ("13-ე მუხლი", [13]),
        ("მე-13 მუხლში რა წერია", [13]),
        ("1-ლი მუხლი", [1]),
        ("What does Article 13 say?", [13]),
        ("21-ე და 26-ე მუხლებში", [21, 26]),
        ("13-ე მუხლის მე-3 პუნქტი", [13]),
    ],
)
def test_named_articles_detects_explicit_citations(question, expected):
    assert named_articles(question) == expected


@pytest.mark.parametrize("question", [
    "რას ამბობს მუხლი 200?",          # no such article
    "პრეზიდენტად არჩევა 40 წლის ასაკიდან შეიძლება",  # numbers without the word article
    "მე-3 პუნქტი რას ითვალისწინებს",   # paragraph, not article
])
def test_named_articles_ignores_non_articles(question):
    assert named_articles(question) == []
