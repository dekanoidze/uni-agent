"""Score the agent on the hard sets (claims, situations, hard questions).

Run: python -m uniagent.run_hard_eval [--heldout | --fresh | --questions] [--route] [--tag NAME | --overwrite]
  --fresh      the second frozen set (eval/fresh_*.jsonl): run once, on the final version only
  --heldout    the frozen held-out sets  -> eval/heldout_results.jsonl, eval/heldout_report.md
  --questions  the 52 plain questions through the current agent -> eval/questions_results.jsonl, eval/questions_report.md
  --route      let the router pick the mode (and score its accuracy) instead of forcing the right mode.
  --tag NAME   write to eval/runs/<set>_NAME_* instead of overwriting the main files (variance runs, experiments).
Default: dev hard sets -> eval/hard_results.jsonl and eval/hard_report.md. Metrics are computed in code, no LLM judge.
A safety-fallback refusal never counts as a correct refusal. Results are saved after every item; the run settings are
written to <results>.meta.json and the report header; a failed item is recorded as ERROR, and 3 in a row stop the run.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from uniagent import agent
from uniagent.stats import fmt_rate

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"


def _load(name: str) -> list[dict]:
    return [json.loads(x) for x in (EVAL / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def _cited(p: dict) -> set[int]:
    return {c["article_number"] for c in p["citations"]}


def _haystack(p: dict) -> str:
    return " ".join([p["answer"]] + [c["quote"] for c in p["citations"]])


def score_claim(row: dict, st: dict) -> dict:
    p = st["payload"]
    ok = not p["refused"] and p["verdict"] == row["verdict"]
    cite = None
    if row["verdict"] != "not_addressed" and row["gold"]:
        cite = bool(set(row["gold"]) & _cited(p))
    return {"correct": ok, "citation_ok": cite, "got": p["verdict"] if not p["refused"] else "REFUSED",
            "expected": row["verdict"], "kind": row["verdict"]}


def score_situation(row: dict, st: dict) -> dict:
    p = st["payload"]
    ok = not p["refused"] and p["verdict"] == row["label"]
    cite = bool(set(row["gold"]) & _cited(p)) if row["label"] != "unclear" else None
    return {"correct": ok, "citation_ok": cite, "got": p["verdict"] if not p["refused"] else "REFUSED",
            "expected": row["label"], "kind": row["label"]}


def _fell_back(st: dict) -> bool:
    return any(s["node"] == "fallback" for s in st["trace"])


def _outcome(p: dict, st: dict) -> str:
    if not p["refused"]:
        return "ANSWERED"
    return "FALLBACK" if _fell_back(st) else "REFUSED"


def score_hard(row: dict, st: dict) -> dict:
    """A refusal counts only when the model itself refused; the verifier's safety fallback (or an API failure) is not
    evidence that the model recognised an unanswerable question."""
    p = st["payload"]
    got = _outcome(p, st)
    if not row["answerable"]:
        return {"correct": got == "REFUSED", "citation_ok": None, "missing": [],
                "got": got, "expected": "REFUSED", "kind": row.get("type", "unanswerable")}
    cite = bool(set(row["gold"]) & _cited(p))
    hay = _haystack(p)
    missing = [m for m in row.get("must_include", []) if m not in hay]
    ok = got == "ANSWERED" and cite and not missing
    return {"correct": ok, "citation_ok": cite, "missing": missing,
            "got": got, "expected": "ANSWERED", "kind": row.get("type", "answerable")}


SETS = [
    ("claims", "claims.jsonl", "claim", "claim", score_claim),
    ("situations", "scenarios.jsonl", "situation", "situation", score_situation),
    ("hard questions", "hard_questions.jsonl", "ask", "question", score_hard),
]


HELDOUT_SETS = [
    ("claims", "heldout_claims.jsonl", "claim", "claim", score_claim),
    ("situations", "heldout_scenarios.jsonl", "situation", "situation", score_situation),
    ("hard questions", "heldout_questions.jsonl", "ask", "question", score_hard),
]

# Second frozen set, written only from articles no earlier set used; run once, on the final version.
FRESH_SETS = [
    ("claims", "fresh_claims.jsonl", "claim", "claim", score_claim),
    ("situations", "fresh_scenarios.jsonl", "situation", "situation", score_situation),
    ("hard questions", "fresh_questions.jsonl", "ask", "question", score_hard),
]

# The 52 plain questions through the current agent (run_eval.py scores the older single-call pipeline).
QUESTION_SETS = [
    ("questions", "questions.jsonl", "ask", "question", score_hard),
]


MAX_CONSECUTIVE_ERRORS = 3


def run_meta(route: bool) -> dict:
    """Settings that decide the result; written next to every run so a report can be traced to its configuration."""
    from datetime import datetime

    from uniagent import answer
    from uniagent.retrieve import chunking_mode, retrieval_mode

    return {"prompt_version": agent.PROMPT_VERSION, "thinking": agent.THINKING_LEVEL, "chunking": chunking_mode(),
            "retrieval": retrieval_mode(),
            "model": agent.DEFAULT_MODEL, "votes": agent.VOTES, "schema": agent.USE_SCHEMA, "cache": "on" if agent.USE_CACHE else "off (fresh model calls)",
            "min_interval_s": answer.MIN_SECONDS_BETWEEN_CALLS, "mode_selection": "router" if route else "forced",
            "date": datetime.now().isoformat(timespec="seconds")}


def _expected_and_kind(row: dict) -> tuple[str, str]:
    if "verdict" in row:
        return row["verdict"], row["verdict"]
    if "label" in row:
        return row["label"], row["label"]
    answerable = row.get("answerable", True)
    return ("ANSWERED" if answerable else "REFUSED"), row.get("type", "answerable" if answerable else "unanswerable")


def _score_one(row: dict, mode: str, text: str, route: bool, scorer) -> dict:
    try:
        st = agent.run(text, None if route else mode)
    except Exception as e:  # noqa: BLE001 - one failed item must not lose the whole run
        expected, kind = _expected_and_kind(row)
        return {"correct": False, "citation_ok": None, "missing": [], "got": "ERROR", "expected": expected, "kind": kind,
                "id": row["id"], "text": text, "mode_used": None, "expected_mode": mode, "router_fallback": False,
                "verified": False, "retries": 0, "fell_back": False, "verify_errors": [],
                "error": f"{type(e).__name__}: {str(e)[:300]}", "answer": ""}
    r = scorer(row, st)
    route_step = next((s for s in st["trace"] if s["node"] == "route"), {})
    r.update(id=row["id"], text=text, mode_used=st["mode"], expected_mode=mode,
             router_fallback=str(route_step.get("how", "")).startswith("fallback"), verified=st["verified"],
             retries=sum(1 for s in st["trace"] if s["node"] == "generate") - 1,
             fell_back=_fell_back(st),
             verify_errors=[s["error"] for s in st["trace"] if s["node"] == "verify" and not s.get("ok")],
             votes=next((s["verdicts"] for s in st["trace"] if s["node"] == "vote" and "verdicts" in s), None),
             answer=st["payload"]["answer"] or st["payload"]["refusal_reason"])
    return r


def _write_rows(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def _report(title: str, meta: dict, results: dict[str, list[dict]], route: bool, stopped: str | None) -> list[str]:
    md = [f"# {title} results", "",
          "Run settings: " + ", ".join(f"{k}={v}" for k, v in meta.items()), ""]
    if stopped:
        md += [f"**Run stopped early: {stopped}. The numbers below cover only the items that ran.**", ""]
    md += ["| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal | Run errors |",
           "|---|---|---|---|---|---|"]
    for label, rows in results.items():
        cites = [r["citation_ok"] for r in rows if r["citation_ok"] is not None]
        md.append(f"| {label} | {sum(r['correct'] for r in rows)}/{len(rows)} | {sum(r['verified'] for r in rows)}/{len(rows)}"
                  f" | {sum(cites)}/{len(cites)} | {sum(r['fell_back'] for r in rows)} | {sum(r['got'] == 'ERROR' for r in rows)} |")
    all_rows = [r for rows in results.values() for r in rows]
    md += ["", f"Overall: {fmt_rate(sum(r['correct'] for r in all_rows), len(all_rows))}"]
    if route:
        measured = [r for r in all_rows if r["got"] != "ERROR" and not r["router_fallback"]]
        md += ["", f"Router accuracy: {fmt_rate(sum(r['mode_used'] == r['expected_mode'] for r in measured), len(measured))}"
               f" (router fallbacks not counted: {sum(r['router_fallback'] for r in all_rows)})"]
    for label, rows in results.items():
        by = defaultdict(lambda: [0, 0])
        for r in rows:
            by[r["kind"]][0] += r["correct"]
            by[r["kind"]][1] += 1
        md += ["", f"## {label}: by type", "", "| Type | Correct |", "|---|---|"]
        md += [f"| {k} | {a}/{b} |" for k, (a, b) in by.items()]
        misses = [r for r in rows if not r["correct"]]
        if misses:
            md += ["", "Misses:", ""]
            for r in misses:
                extra = f", missing {r['missing']}" if r.get("missing") else ""
                why = f"; verifier said: {r['verify_errors'][-1]}" if r.get("fell_back") and r.get("verify_errors") else ""
                err = f"; error: {r['error']}" if r.get("error") else ""
                md.append(f"- **{r['id']}** got {r['got']}, expected {r['expected']}{extra}{why}{err}")
    return md


CONFIG_KEYS = ("prompt_version", "thinking", "chunking", "retrieval", "model", "votes", "schema", "mode_selection")


def overwrite_problem(report_path: Path, meta_path: Path, meta: dict) -> str | None:
    """Why an untagged run must not replace an official report, or None if it may."""
    if not report_path.exists():
        return None
    if not meta_path.exists():
        return f"{report_path.name} exists and has no recorded settings"
    old = json.loads(meta_path.read_text(encoding="utf-8"))
    diff = [f"{k}: {old.get(k)} -> {meta.get(k)}" for k in CONFIG_KEYS if old.get(k) != meta.get(k)]
    return f"{report_path.name} was made with different settings ({'; '.join(diff)})" if diff else None


def main(argv: list[str] | None = None) -> None:
    argv = list(argv if argv is not None else sys.argv[1:])
    route = "--route" in argv
    heldout = "--heldout" in argv
    questions = "--questions" in argv
    fresh = "--fresh" in argv
    tag = argv[argv.index("--tag") + 1] if "--tag" in argv and argv.index("--tag") + 1 < len(argv) else None
    prefix = "heldout" if heldout else "fresh" if fresh else "questions" if questions else "hard"
    sets = HELDOUT_SETS if heldout else FRESH_SETS if fresh else QUESTION_SETS if questions else SETS
    out_dir = EVAL / "runs" if tag else EVAL
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{prefix}_{tag}" if tag else prefix
    results_path, report_path = out_dir / f"{stem}_results.jsonl", out_dir / f"{stem}_report.md"
    meta = run_meta(route)
    problem = None if tag or "--overwrite" in argv else overwrite_problem(
        report_path, out_dir / f"{stem}_results.meta.json", meta)
    if problem:
        raise SystemExit(f"{problem}. Use --tag NAME to write to eval/runs/, or --overwrite to replace it.")
    title = ("Held-out-set" if heldout else "Fresh frozen set" if fresh
             else "Plain-question (current agent)" if questions else "Hard-set")

    results: dict[str, list[dict]] = {}
    out_rows: list[dict] = []
    stopped, streak = None, 0
    for label, fname, mode, text_key, scorer in sets:
        rows = results.setdefault(label, [])
        for row in _load(fname):
            r = _score_one(row, mode, row[text_key] if text_key in row else row["situation"], route, scorer)
            rows.append(r)
            out_rows.append({"set": label, **r})
            _write_rows(results_path, out_rows)
            print(f"{r['id']}: {'OK ' if r['correct'] else 'MISS'} got={r['got']} expected={r['expected']}"
                  f"{' missing=' + str(r['missing']) if r.get('missing') else ''}{' error=' + r['error'] if r.get('error') else ''}",
                  flush=True)
            streak = streak + 1 if r["got"] == "ERROR" else 0
            if streak >= MAX_CONSECUTIVE_ERRORS:
                stopped = f"{streak} errors in a row (last: {r['error']})"
                break
        if stopped:
            break

    (out_dir / f"{stem}_results.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    md = _report(title, meta, results, route, stopped)
    report_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md[:14]))
    if stopped:
        raise SystemExit(f"stopped early: {stopped}; partial results in {results_path}")


if __name__ == "__main__":
    main()
