"""Structure checks for the parsed Constitution.

Expected values come from reading the official PDF text (see docs/02-idea-brainstorm.md):
78 articles, 11 chapters, Article 4 has 5 paragraphs, Article 26 has 4 paragraphs and a title
that wraps onto a second line, Article 77 has 7 paragraphs.
"""

import re

import pytest

from uniagent import ingest


@pytest.fixture(scope="module")
def data():
    return ingest.build()


@pytest.fixture(scope="module")
def arts(data):
    return {a["number"]: a for a in data["articles"]}


def test_78_articles_numbered_contiguously(data):
    numbers = [a["number"] for a in data["articles"]]
    assert numbers == list(range(1, 79))


def test_eleven_chapters(data):
    assert len({a["chapter_number"] for a in data["articles"]}) == 11


def test_amendment_dates_captured(data):
    assert data["source"]["amendment_dates"] == ["2017-10-19", "2018-04-02"]


def test_no_noise_left_in_text(data):
    for a in data["articles"]:
        blob = a["title"] + "\n" + a["text"]
        assert "matsne.gov.ge" not in blob, a["number"]
        assert "ვებგვერდი" not in blob, a["number"]
        assert "#" not in blob, a["number"]
        assert not re.search(r"--\s*\d+\s+of\s+\d+\s*--", blob), a["number"]


def test_titles_are_complete(data):
    for a in data["articles"]:
        assert a["title"], a["number"]
        assert not re.search(r"(,|\sდა|\sან)$", a["title"]), (a["number"], a["title"])


@pytest.mark.parametrize(
    "number,expected_title,body_starts_with",
    [
        (8, "სახელმწიფოსა და საქართველოს სამოციქულო ავტოკეფალური მართლმადიდებელი ეკლესიის ურთიერთობა", "რწმენისა და აღმსარებლობის"),
        (15, "პირადი და ოჯახური ცხოვრების, პირადი სივრცისა და კომუნიკაციის ხელშეუხებლობის უფლებები", "1. ადამიანის პირადი"),
        (17, "აზრის, ინფორმაციის, მასობრივი ინფორმაციის საშუალებათა და ინტერნეტის თავისუფლების უფლებები", "1. აზრისა და მისი"),
        (
            18,
            "სამართლიანი ადმინისტრაციული წარმოების, საჯარო ინფორმაციის ხელმისაწვდომობის, ინფორმაციული თვითგამორკვევისა და საჯარო ხელისუფლების მიერ მიყენებული ზიანის ანაზღაურების უფლებები",
            "1. ყველას აქვს ადმინისტრაციული",
        ),
        (78, "ევროპულ და ევროატლანტიკურ სტრუქტურებში ინტეგრაცია", "კონსტიტუციურმა ორგანოებმა"),
        (12, "პიროვნების თავისუფალი განვითარების უფლება", "ყველას აქვს საკუთარი"),
    ],
)
def test_wrapped_titles_are_complete_and_not_leaked_into_body(arts, number, expected_title, body_starts_with):
    a = arts[number]
    assert a["title"] == expected_title
    assert a["text"].startswith(body_starts_with)


def test_article_26_title_wraps_and_has_four_paragraphs(arts):
    a = arts[26]
    assert "მეწარმეობის თავისუფლება" in a["title"]
    assert "შრომის თავისუფლება" in a["title"]
    assert [p["n"] for p in a["paragraphs"]] == [1, 2, 3, 4]


def test_article_4_has_five_paragraphs(arts):
    assert [p["n"] for p in arts[4]["paragraphs"]] == [1, 2, 3, 4, 5]


def test_article_77_has_seven_paragraphs(arts):
    assert [p["n"] for p in arts[77]["paragraphs"]] == [1, 2, 3, 4, 5, 6, 7]


def test_article_78_single_unnumbered_paragraph(arts):
    a = arts[78]
    assert len(a["paragraphs"]) == 1 and a["paragraphs"][0]["n"] is None
    assert "ევროპის კავშირსა" in a["text"]


def test_hyphenated_compound_is_rejoined(arts):
    assert "საყოველთაო-სახალხო" in arts[77]["text"]


def test_signature_block_excluded(arts):
    assert "ედუარდ შევარდნაძე" not in arts[78]["text"]
