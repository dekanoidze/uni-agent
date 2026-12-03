"""Agent graph tests with a fake model: no network, no embeddings."""

import json
from types import SimpleNamespace

import pytest

from uniagent import agent
from uniagent.agent import Payload, verify

ARTICLES = {13: {"number": 13, "text": "დაკავებული პირი სასამართლოს წარედგინება არაუგვიანეს 48 საათისა."}}
HITS = [{"article_number": 13, "title": "თავისუფლება", "text": ARTICLES[13]["text"], "score": 0.9}]
GOOD_QUOTE = "არაუგვიანეს 48 საათისა"


def _p(**kw):
    return Payload(**kw)


# ----------------------------------------------------------------------------- verify
def test_verify_claim_requires_valid_verdict():
    ok, err = verify(_p(verdict="maybe", answer="x", citations=[]), "claim", ARTICLES)
    assert not ok and "verdict" in err


def test_verify_supported_needs_quote_but_not_addressed_does_not():
    assert not verify(_p(verdict="supported", answer="x"), "claim", ARTICLES)[0]
    assert verify(_p(verdict="not_addressed", answer="x"), "claim", ARTICLES)[0]


def test_verify_unclear_situation_without_quote_is_allowed():
    assert verify(_p(verdict="unclear", answer="x"), "situation", ARTICLES)[0]
    assert not verify(_p(verdict="lawful", answer="x"), "situation", ARTICLES)[0]


def test_verify_rejects_fabricated_quote_and_missing_article():
    bad = _p(verdict="unlawful", answer="x", citations=[{"article_number": 13, "quote": "ფიქცია"}])
    assert "verbatim" in verify(bad, "situation", ARTICLES)[1]
    gone = _p(verdict="unlawful", answer="x", citations=[{"article_number": 200, "quote": "x"}])
    assert "does not exist" in verify(gone, "situation", ARTICLES)[1]


def test_verify_ask_rejects_verdict_and_accepts_good_quote():
    good = _p(answer="48 საათი", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])
    assert verify(good, "ask", ARTICLES)[0]
    assert not verify(_p(verdict="supported", answer="x", citations=good.citations), "ask", ARTICLES)[0]


# ----------------------------------------------------------------------------- graph
@pytest.fixture
def fake_env(monkeypatch, tmp_path):
    monkeypatch.setattr(agent, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(agent, "retrieve_with_context", lambda text, **kw: [{**h, "via": "search"} for h in HITS])
    monkeypatch.setattr(agent, "load_articles", lambda: list(ARTICLES.values()))
    monkeypatch.setattr(agent, "_client", lambda: None)
    calls = []

    def install(replies):
        it = iter(replies)

        def fake_generate(client, model, prompt, config=None):
            calls.append(prompt)
            return SimpleNamespace(text=next(it))

        monkeypatch.setattr(agent.base, "_generate_with_limits", fake_generate)
        return calls

    return install


PLAN = json.dumps({"queries": ["დაკავება"]}, ensure_ascii=False)


def _reply(**kw):
    return json.dumps({"refused": False, "refusal_reason": None, **kw}, ensure_ascii=False)


def test_graph_happy_path_claim(fake_env):
    fake_env([PLAN, _reply(verdict="supported", answer="ზუსტია", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    assert st["verified"] and st["payload"]["verdict"] == "supported"
    assert [s["node"] for s in st["trace"]] == ["guard", "route", "plan", "retrieve", "generate", "verify", "finish"]


def test_graph_retries_after_fake_quote_then_succeeds(fake_env):
    bad = _reply(verdict="unlawful", answer="x", citations=[{"article_number": 13, "quote": "გამოგონილი"}])
    good = _reply(verdict="unlawful", answer="x", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])
    calls = fake_env([PLAN, bad, good])
    st = agent.build_graph().invoke({"text": "80 საათი", "forced_mode": "situation", "trace": []})
    assert st["verified"] and len(calls) == 3
    assert "ვერ გაიარა შემოწმება" in calls[2]  # the error is fed back into the second prompt
    assert [s["node"] for s in st["trace"]].count("generate") == 2


def test_graph_falls_back_to_refusal_when_quotes_never_verify(fake_env):
    bad = _reply(verdict="unlawful", answer="x", citations=[{"article_number": 13, "quote": "გამოგონილი"}])
    calls = fake_env([PLAN] + [bad] * 5)
    st = agent.build_graph().invoke({"text": "q", "forced_mode": "situation", "trace": []})
    assert st["payload"]["refused"] and len(calls) == agent.MAX_RETRIES + 2
    assert st["trace"][-2]["node"] == "fallback"


def test_graph_guard_blocks_empty_and_huge_input_without_model_call(fake_env):
    calls = fake_env([])
    g = agent.build_graph()
    for text in ["   ", "ა" * (agent.MAX_INPUT_CHARS + 1)]:
        st = g.invoke({"text": text, "forced_mode": None, "trace": []})
        assert st["payload"]["refused"]
    assert calls == []


def test_router_falls_back_to_ask_on_garbage(fake_env):
    fake_env(["not json", _reply(answer="x", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])])
    st = agent.build_graph().invoke({"text": "ვინ ირჩევს პრეზიდენტს", "forced_mode": None, "trace": []})
    route_step = next(s for s in st["trace"] if s["node"] == "route")
    assert route_step["mode"] == "ask" and "fallback" in route_step["how"]


def test_invalid_json_is_retried_not_accepted_as_a_refusal(fake_env):
    good = _reply(verdict="supported", answer="ზუსტია", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])
    calls = fake_env([PLAN, "{broken", good])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    assert st["verified"] and st["payload"]["verdict"] == "supported" and len(calls) == 3
    assert "invalid JSON" in calls[2]


def test_plan_skipped_for_ask_and_used_for_claims(fake_env):
    fake_env([_reply(answer="x", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])])
    st = agent.build_graph().invoke({"text": "q", "forced_mode": "ask", "trace": []})
    assert next(s for s in st["trace"] if s["node"] == "plan")["queries"] == []
