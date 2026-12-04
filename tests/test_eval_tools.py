import json

import pytest

from uniagent import compare_runs, run_hard_eval as rhe, variance_report


def _row(i, correct, got="supported", text=None):
    r = {"id": i, "correct": correct, "got": got}
    if text:
        r["text"] = text
    return r


def test_compare_warns_about_missing_items_edited_text_and_disjoint_files():
    base = {"a": _row("a", True, text="x"), "b": _row("b", False)}
    cand = {"a": _row("a", True, text="changed"), "c": _row("c", True)}
    warn = compare_runs.warnings(base, cand)
    assert any("only in baseline" in w for w in warn) and any("only in candidate" in w for w in warn)
    assert any("different item text" in w for w in warn)
    assert any("no common items" in w for w in compare_runs.warnings({"a": _row("a", True)}, {"z": _row("z", True)}))


def test_compare_lists_output_changes_that_kept_correctness():
    lines = compare_runs.compare({"a": _row("a", False, "contradicted")}, {"a": _row("a", False, "not_addressed")})
    assert any("output changed but correctness did not: 1" in l for l in lines)


def test_compare_and_variance_print_usage_instead_of_crashing():
    with pytest.raises(SystemExit):
        compare_runs.main([])
    with pytest.raises(SystemExit):
        variance_report.main(["only_one.jsonl"])


def test_variance_report_three_runs_and_never_overwrites_without_out(tmp_path):
    paths = []
    for k, flip in enumerate([True, False, True]):
        p = tmp_path / f"r{k}.jsonl"
        p.write_text("\n".join(json.dumps(r) for r in [_row("a", True), _row("b", flip, "x" if flip else "y")]), encoding="utf-8")
        paths.append(str(p))
    md = variance_report.report(paths, [variance_report._load(p) for p in paths], "t")
    text = "\n".join(md)
    assert "Spread of the overall score: 1 to 2 of 2" in text and "- b: run 1 OK" in text
    variance_report.main(paths)
    assert not (tmp_path / "variance_report.md").exists()


def test_hard_eval_records_errors_keeps_partial_results_and_writes_settings(tmp_path, monkeypatch):
    calls = {"n": 0}

    def flaky(text, mode):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("Gemini kept returning rate-limit/unavailable errors")
        return {"mode": "claim", "verified": True,
                "payload": {"refused": False, "answer": "a", "refusal_reason": None, "verdict": "supported",
                            "citations": [{"article_number": 1, "quote": "q"}]},
                "trace": [{"node": "route", "how": "forced by caller"}, {"node": "generate"}, {"node": "verify", "ok": True}]}

    monkeypatch.setattr(rhe.agent, "run", flaky)
    monkeypatch.setattr(rhe, "EVAL", tmp_path)
    monkeypatch.setattr(rhe, "_load", lambda name: [{"id": f"c{i}", "claim": "x", "verdict": "supported", "gold": [1]} for i in range(2)])
    monkeypatch.setattr(rhe, "SETS", [("claims", "claims.jsonl", "claim", "claim", rhe.score_claim)])
    rhe.main(["--tag", "t1"])
    rows = [json.loads(l) for l in (tmp_path / "runs" / "hard_t1_results.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["got"] for r in rows] == ["ERROR", "supported"] and rows[0]["text"] == "x"
    meta = json.loads((tmp_path / "runs" / "hard_t1_results.meta.json").read_text(encoding="utf-8"))
    assert meta["prompt_version"] == rhe.agent.PROMPT_VERSION and "chunking" in meta
    report = (tmp_path / "runs" / "hard_t1_report.md").read_text(encoding="utf-8")
    assert "Run settings: prompt_version=" in report and "error: RuntimeError" in report


def test_hard_eval_stops_after_three_errors_in_a_row(tmp_path, monkeypatch):
    def broken(text, mode):
        raise RuntimeError("quota")

    monkeypatch.setattr(rhe.agent, "run", broken)
    monkeypatch.setattr(rhe, "EVAL", tmp_path)
    monkeypatch.setattr(rhe, "_load", lambda name: [{"id": f"c{i}", "claim": "x", "verdict": "supported", "gold": [1]} for i in range(10)])
    monkeypatch.setattr(rhe, "SETS", [("claims", "claims.jsonl", "claim", "claim", rhe.score_claim)])
    with pytest.raises(SystemExit):
        rhe.main([])
    rows = (tmp_path / "hard_results.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 3
    assert "Run stopped early" in (tmp_path / "hard_report.md").read_text(encoding="utf-8")


def test_untagged_run_does_not_replace_a_report_made_with_other_settings(tmp_path):
    from uniagent.run_hard_eval import overwrite_problem

    report, meta_path = tmp_path / "hard_report.md", tmp_path / "hard_results.meta.json"
    meta = {"prompt_version": "v2", "thinking": "MEDIUM", "chunking": "article", "model": "m", "votes": 3,
            "mode_selection": "forced", "date": "today"}
    assert overwrite_problem(report, meta_path, meta) is None
    report.write_text("old", encoding="utf-8")
    assert "no recorded settings" in overwrite_problem(report, meta_path, meta)
    meta_path.write_text(json.dumps({**meta, "prompt_version": "v1", "date": "yesterday"}), encoding="utf-8")
    assert "prompt_version: v1 -> v2" in overwrite_problem(report, meta_path, meta)
    meta_path.write_text(json.dumps({**meta, "date": "yesterday"}), encoding="utf-8")
    assert overwrite_problem(report, meta_path, meta) is None
