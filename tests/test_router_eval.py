from uniagent.router_eval import report


def _r(i, exp, got, fb=False):
    return {"id": i, "text": "t", "expected": exp, "got": got, "how": "fallback (X)" if fb else "model", "fallback": fb}


def test_report_excludes_fallbacks_and_lists_disagreements():
    rows = [_r("a", "ask", "ask"), _r("b", "claim", "ask"), _r("c", "situation", "ask", fb=True)]
    text = "\n".join(report(rows, "T"))
    assert "Router accuracy: 1/2" in text
    assert "fell back (not counted): 1" in text
    assert "**b** expected claim, got ask" in text and "**c**" not in text
