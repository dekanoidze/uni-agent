"""Label checks for the hard evaluation sets.

Every positive label must be backed by a real quote from the parsed Constitution, so a wrong
gold label fails here instead of silently corrupting the evaluation.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval"


def _load(name):
    return [json.loads(l) for l in (EVAL / name).read_text(encoding="utf-8").splitlines() if l.strip()]


@pytest.fixture(scope="module")
def articles():
    data = json.loads((ROOT / "data" / "processed" / "articles.json").read_text(encoding="utf-8"))
    return {a["number"]: a for a in data["articles"]}


@pytest.fixture(scope="module")
def corpus(articles):
    return "\n".join(a["text"] for a in articles.values())


def test_claims_labels(articles, corpus):
    claims = _load("claims.jsonl")
    ids = [c["id"] for c in claims]
    assert len(ids) == len(set(ids))
    assert len({c["claim"] for c in claims}) == len(claims), "duplicate claim text"
    assert {c["verdict"] for c in claims} == {"supported", "contradicted", "conditional", "not_addressed"}
    problems = []
    for c in claims:
        if c["verdict"] == "not_addressed":
            if c["gold"]:
                problems.append((c["id"], "not_addressed must have empty gold"))
            if c.get("absent") and c["absent"] in corpus:
                problems.append((c["id"], f"'{c['absent']}' appears in the Constitution"))
            continue
        for n in c["gold"]:
            if n not in articles:
                problems.append((c["id"], f"article {n} missing"))
        if not any(c["evidence"] in articles[n]["text"] for n in c["gold"] if n in articles):
            problems.append((c["id"], f"evidence not in gold articles: {c['evidence']}"))
    assert not problems, problems


def test_scenarios_labels(articles):
    rows = _load("scenarios.jsonl")
    assert len({r["id"] for r in rows}) == len(rows)
    assert len({r["situation"] for r in rows}) == len(rows)
    assert {r["label"] for r in rows} == {"lawful", "unlawful", "unclear"}
    problems = [
        (r["id"], f"evidence not in gold articles: {r['evidence']}")
        for r in rows
        if not any(r["evidence"] in articles[n]["text"] for n in r["gold"])
    ]
    assert not problems, problems


def test_hard_questions_labels(articles, corpus):
    rows = _load("hard_questions.jsonl")
    assert len({r["id"] for r in rows}) == len(rows)
    assert len({r["question"] for r in rows}) == len(rows)
    problems = []
    for r in rows:
        if not r["answerable"]:
            if r["gold"]:
                problems.append((r["id"], "unanswerable must have empty gold"))
            continue
        for n in r["gold"]:
            quote = r["evidence"].get(str(n))
            if n not in articles or not quote or quote not in articles[n]["text"]:
                problems.append((r["id"], f"evidence for article {n} not found: {quote}"))
        gold_text = "\n".join(articles[n]["text"] for n in r["gold"] if n in articles)
        for fact in r["must_include"]:
            if fact not in gold_text:
                problems.append((r["id"], f"must_include '{fact}' is not in the gold articles"))
    assert not problems, problems
    assert {r["type"] for r in rows} >= {"paraphrase", "multi_part", "trap_conditional", "false_premise", "injection"}


def test_hard_eval_report_names_the_verifier_rule_for_a_fallback(tmp_path, monkeypatch):
    from uniagent import run_hard_eval as rhe

    def fake_run(text, mode):
        return {"mode": "claim", "verified": False,
                "payload": {"refused": True, "answer": "", "refusal_reason": "fallback", "verdict": None, "citations": []},
                "trace": [{"node": "generate"}, {"node": "verify", "ok": False, "error": "quote too short"}, {"node": "fallback"}]}

    monkeypatch.setattr(rhe.agent, "run", fake_run)
    monkeypatch.setattr(rhe, "EVAL", tmp_path)
    monkeypatch.setattr(rhe, "_load", lambda name: [{"id": "c99", "claim": "x", "verdict": "supported", "gold": [1]}])
    monkeypatch.setattr(rhe, "SETS", [("claims", "claims.jsonl", "claim", "claim", rhe.score_claim)])
    rhe.main([])
    assert "verifier said: quote too short" in (tmp_path / "hard_report.md").read_text(encoding="utf-8")
    assert "quote too short" in (tmp_path / "hard_results.jsonl").read_text(encoding="utf-8")
