"""Agent graph tests with a fake model: no network, no embeddings."""

import json
from types import SimpleNamespace

import pytest

from uniagent import agent
from uniagent.agent import snap_quote, Payload, paragraph_of, unsupported_numbers, verify, verdict_from_conditions, ConditionCheck

ARTICLES = {13: {"number": 13, "text": "დაკავებული პირი სასამართლოს წარედგინება არაუგვიანეს 48 საათისა."}}
HITS = [{"article_number": 13, "title": "თავისუფლება", "text": ARTICLES[13]["text"], "score": 0.9}]
GOOD_QUOTE = "წარედგინება არაუგვიანეს 48 საათისა"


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
    monkeypatch.setattr(agent, "VOTES", 1)
    calls = []

    def install(replies):
        it = iter(replies)

        def fake_generate(model, prompt, config=None):
            calls.append(prompt)
            reply = next(it)
            if isinstance(reply, Exception):
                raise reply
            return SimpleNamespace(text=reply)

        monkeypatch.setattr(agent.llm, "generate", fake_generate)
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


# ----------------------------------------------------------------------------- new verifier rules
def test_verify_rejects_too_short_quote():
    short = _p(answer="x", citations=[{"article_number": 13, "quote": "48 საათისა"}])
    ok, err = verify(short, "ask", ARTICLES)
    assert not ok and "too short" in err


def test_verify_allows_short_quote_that_is_a_whole_sentence():
    arts = {32: {"text": "1. საქართველო მფარველობს თავის მოქალაქეს განურჩევლად მისი ადგილსამყოფლისა.\n3. მოქალაქეობის ჩამორთმევა დაუშვებელია.\n4. გაძევება დაუშვებელია.", "paragraphs": []}}
    whole = _p(answer="x", citations=[{"article_number": 32, "quote": "მოქალაქეობის ჩამორთმევა დაუშვებელია."}])
    assert verify(whole, "ask", arts) == (True, None)
    fragment = _p(answer="x", citations=[{"article_number": 32, "quote": "დაუშვებელია"}])
    ok, err = verify(fragment, "ask", arts)
    assert not ok and "too short" in err


def test_unsupported_numbers_allows_sources_question_and_references():
    cited = [ARTICLES[13]["text"]]
    # 48 is in the article, 30 in the question, 13 and 3 are article/paragraph references
    ans = "13-ე მუხლის მე-3 პუნქტის მიხედვით 48 საათია; თქვენი 30 საათი ნაკლებია."
    assert unsupported_numbers(ans, "30 საათი", cited, [13]) == []
    # 40 is a sum the model made up
    assert unsupported_numbers("ჯამში 40 საათია", "30 საათი", cited, [13]) == ["40"]


def test_verify_flags_invented_number_only_when_question_is_given():
    p = _p(answer="ჯამში 40 საათია", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])
    assert verify(p, "ask", ARTICLES)[0]  # no question: numeric check skipped (old behaviour)
    ok, err = verify(p, "ask", ARTICLES, "30 საათი")
    assert not ok and "40" in err


def test_paragraph_of_finds_the_paragraph_containing_the_quote():
    art = {"paragraphs": [{"n": 1, "text": "პირველი პუნქტი აქ არის"}, {"n": 2, "text": "მეორე პუნქტი სხვა ტექსტი"}]}
    assert paragraph_of("მეორე პუნქტი", art) == 2
    assert paragraph_of("პირველი პუნქტი აქ არის მეორე პუნქტი", art) is None  # spans paragraphs
    assert paragraph_of("x", {"text": "x"}) is None


def test_graph_sets_computed_paragraph_on_verified_citations(fake_env):
    fake_env([PLAN, _reply(verdict="supported", answer="ზუსტია",
                           citations=[{"article_number": 13, "quote": GOOD_QUOTE, "paragraph": 99}])])
    ARTICLES[13]["paragraphs"] = [{"n": 3, "text": ARTICLES[13]["text"]}]
    try:
        st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    finally:
        del ARTICLES[13]["paragraphs"]
    assert st["payload"]["citations"][0]["paragraph"] == 3  # the model's claimed 99 is overwritten


def test_verdict_from_conditions_situation_and_claim():
    assert verdict_from_conditions("situation", [ConditionCheck(status="not_met")]) == "unlawful"
    assert verdict_from_conditions("situation", [ConditionCheck(status="met"), ConditionCheck(status="met")]) == "lawful"
    assert verdict_from_conditions("situation", [ConditionCheck(status="met"), ConditionCheck(status="unknown")]) == "unclear"
    assert verdict_from_conditions("claim", [ConditionCheck(status="met")]) == "supported"
    assert verdict_from_conditions("claim", [ConditionCheck(status="not_met")]) == "contradicted"
    assert verdict_from_conditions("claim", [ConditionCheck(status="met"), ConditionCheck(status="unknown")]) == "conditional"
    assert verdict_from_conditions("claim", [ConditionCheck(status="unknown")]) == "not_addressed"


def test_verify_condition_quote_required():
    arts = {13: {"text": ARTICLES[13]["text"], "paragraphs": []}}
    pl = _p(verdict="supported", answer="x", citations=[{"article_number": 13, "quote": GOOD_QUOTE}],
            conditions=[{"id": "a", "status": "met", "quote": "", "article_number": 13}])
    ok, err = verify(pl, "claim", arts)
    assert not ok and "needs a quote" in err


# ----------------------------------------------------------------------------- quote repair
ART = ("1. საქართველოს პრეზიდენტი არის სახელმწიფოს მეთაური, ქვეყნის ერთიანობისა და \nეროვნული დამოუკიდებლობის გარანტი.\n"
       "2. დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 48 საათისა.\n"
       "3. საქართველოდან მოქალაქის გაძევება დაუშვებელია.")


def test_quote_with_line_break_in_article_is_accepted():
    arts = {1: {"text": ART, "paragraphs": []}}
    pl = _p(answer="x", citations=[{"article_number": 1, "quote": "ქვეყნის ერთიანობისა და ეროვნული დამოუკიდებლობის გარანტი"}])
    assert verify(pl, "ask", arts) == (True, None)


def test_snap_fixes_small_copy_error_and_returns_article_text():
    fixed = snap_quote("დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 48 საათისა", ART)
    assert fixed is not None and fixed in " ".join(ART.split())
    near = snap_quote("დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 48 საათის", ART)
    assert near is not None and near.endswith("48 საათისა.")


def test_snap_refuses_changed_number_or_dropped_negation_or_short_quote():
    assert snap_quote("დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 72 საათისა", ART) is None
    assert snap_quote("საქართველოდან მოქალაქის გაძევება შესაძლებელია", ART) is None
    assert snap_quote("მოქალაქის გაძევება დაუშვებელია", ART) is None  # fewer than 4 words
    assert snap_quote("მთლიანად სხვა ტექსტი რომელიც მუხლში არ წერია საერთოდ", ART) is None


def test_verify_node_snaps_near_miss_condition_quote(monkeypatch):
    monkeypatch.setattr(agent, "load_articles", lambda: [{"number": 1, "text": ART, "paragraphs": []}])
    near = "დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 48 საათის"
    payload = _p(answer="x", conditions=[{"id": "c1", "text": "t", "status": "met", "article_number": 1, "quote": near}],
                 citations=[{"article_number": 1, "quote": "დაკავებული პირი სასამართლოში უნდა წარედგინოს არაუგვიანეს 48 საათისა"}])
    state = {"payload": payload.model_dump(), "mode": "situation", "text": "q", "hits": [], "from_cache": True, "attempts": 0}
    out = agent.verify_node(state)
    assert out["verified"], out["error"]
    assert out["payload"]["conditions"][0]["quote"] in " ".join(ART.split())


def test_pending_condition_gives_conditional_for_claims_but_wrong_detail_still_contradicts():
    pend = ConditionCheck(status="pending", article_number=1, quote="x")
    assert verdict_from_conditions("claim", [ConditionCheck(status="met"), pend]) == "conditional"
    assert verdict_from_conditions("claim", [ConditionCheck(status="not_met"), pend]) == "contradicted"
    assert verdict_from_conditions("situation", [ConditionCheck(status="met"), pend]) == "unclear"


def test_pending_condition_needs_a_quote():
    pl = _p(answer="x", conditions=[{"id": "c1", "text": "t", "status": "pending", "article_number": 13, "quote": ""}])
    ok, err = agent._verify_conditions(pl, ARTICLES)
    assert not ok and "needs a quote" in err


def test_exception_condition_makes_a_claim_conditional_but_a_wrong_detail_still_contradicts():
    exc = ConditionCheck(text="t", status="exception", article_number=1, quote="x")
    assert verdict_from_conditions("claim", [ConditionCheck(status="met", quote="y"), exc]) == "conditional"
    assert verdict_from_conditions("claim", [exc]) == "conditional"
    assert verdict_from_conditions("claim", [ConditionCheck(status="not_met"), exc]) == "contradicted"


def test_quoted_unknown_conditions_never_produce_not_addressed():
    quoted = ConditionCheck(text="t", status="unknown", article_number=1, quote="მუხლის ტექსტი")
    assert verdict_from_conditions("claim", [quoted]) is None
    assert verdict_from_conditions("claim", [ConditionCheck(text="t", status="unknown")]) == "not_addressed"


def test_exception_condition_needs_a_quote():
    pl = _p(answer="x", conditions=[{"id": "c1", "text": "t", "status": "exception", "article_number": 13, "quote": ""}])
    ok, err = agent._verify_conditions(pl, ARTICLES)
    assert not ok and "needs a quote" in err


def _claim(verdict, quote=None):
    return _reply(verdict=verdict, answer="x", citations=[{"article_number": 13, "quote": quote or GOOD_QUOTE}])


def test_vote_stops_after_two_agreeing_opinions(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "VOTES", 3)
    calls = fake_env([PLAN, _claim("supported"), _claim("supported")])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    assert st["payload"]["verdict"] == "supported" and len(calls) == 3
    assert next(s for s in st["trace"] if s["node"] == "vote")["verdicts"] == ["supported", "supported"]


def test_vote_majority_overrides_a_lone_first_answer(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "VOTES", 3)
    calls = fake_env([PLAN, _claim("conditional"), _claim("supported"), _claim("supported")])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    step = next(s for s in st["trace"] if s["node"] == "vote")
    assert st["payload"]["verdict"] == "supported" and step["changed"] and len(calls) == 4


def test_vote_ignores_opinions_that_fail_verification_and_keeps_first_on_a_tie(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "VOTES", 3)
    fake_env([PLAN, _claim("conditional"), _claim("supported"), _claim("contradicted", quote="გამოგონილი ციტატა აქ არის")])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    step = next(s for s in st["trace"] if s["node"] == "vote")
    assert step["verdicts"] == ["conditional", "supported"] and st["payload"]["verdict"] == "conditional"


def test_vote_is_skipped_for_ask_mode(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "VOTES", 3)
    calls = fake_env([_reply(answer="48 საათი", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "ask", "trace": []})
    assert st["verified"] and len(calls) == 1 and not any(s["node"] == "vote" for s in st["trace"])


def test_failed_extra_opinion_keeps_the_verified_first_answer(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "VOTES", 3)
    calls = fake_env([PLAN, _claim("supported"), ConnectionError("getaddrinfo failed"), ConnectionError("getaddrinfo failed")])
    st = agent.build_graph().invoke({"text": "48 საათი", "forced_mode": "claim", "trace": []})
    assert st["verified"] and st["payload"]["verdict"] == "supported" and len(calls) == 4


def test_answer_cache_is_keyed_by_the_prompt_so_an_edited_prompt_misses(fake_env, monkeypatch):
    monkeypatch.setattr(agent, "USE_CACHE", True)
    good = _reply(answer="48 საათი", citations=[{"article_number": 13, "quote": GOOD_QUOTE}])
    calls = fake_env([good, good])
    g = agent.build_graph()
    g.invoke({"text": "48 საათი", "forced_mode": "ask", "trace": []})
    st = g.invoke({"text": "48 საათი", "forced_mode": "ask", "trace": []})
    assert len(calls) == 1 and next(s for s in st["trace"] if s["node"] == "generate")["source"] == "cache"
    monkeypatch.setattr(agent, "ASK_PROMPT", agent.ASK_PROMPT + "\nახალი წესი.")
    g.invoke({"text": "48 საათი", "forced_mode": "ask", "trace": []})
    assert len(calls) == 2


@pytest.mark.parametrize("status", ["pending", "exception"])
def test_situation_rejects_claim_only_statuses(status):
    pl = _p(verdict="unclear", answer="x", citations=[{"article_number": 13, "quote": GOOD_QUOTE}],
            conditions=[{"id": "c1", "text": "t", "status": status, "article_number": 13, "quote": GOOD_QUOTE}])
    ok, err = verify(pl, "situation", ARTICLES)
    assert not ok and "only for claims" in err
    pl.verdict = "conditional"
    assert verify(pl, "claim", ARTICLES)[0]
