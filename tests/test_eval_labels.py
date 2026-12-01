"""Validate the evaluation labels against the parsed Constitution.

Every answerable question must name gold article(s) whose text really contains the
`evidence` quote. This catches wrong labels written by hand (or by a model).
"""

import json
from pathlib import Path

import pytest

from uniagent import ingest

QUESTIONS = Path(__file__).resolve().parents[1] / "eval" / "questions.jsonl"


@pytest.fixture(scope="module")
def articles():
    return {a["number"]: a for a in ingest.build()["articles"]}


@pytest.fixture(scope="module")
def questions():
    return [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_question_counts(questions):
    assert sum(q["answerable"] for q in questions) == 32
    assert sum(not q["answerable"] for q in questions) == 20
    texts = [q["question"] for q in questions]
    assert len(texts) == len(set(texts)), "duplicate question text"
    assert len({q["id"] for q in questions}) == len(questions)


def test_answerable_questions_have_verified_evidence(questions, articles):
    problems = []
    for q in questions:
        if not q["answerable"]:
            assert q["gold"] == []
            continue
        for n in q["gold"]:
            if n not in articles:
                problems.append((q["id"], f"article {n} missing"))
            elif q["evidence"] not in articles[n]["text"]:
                problems.append((q["id"], f"evidence not in article {n}: {q['evidence']}"))
    assert not problems, problems
