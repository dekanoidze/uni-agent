"""Score the agent on the hard sets (claims, situations, hard questions).

Run: python -m uniagent.run_hard_eval [--heldout | --questions] [--route]
  --heldout    the frozen held-out sets  -> eval/heldout_results.jsonl, eval/heldout_report.md
  --questions  the 52 plain questions through the current agent -> eval/questions_results.jsonl, eval/questions_report.md
  --route      let the router pick the mode (and score its accuracy) instead of forcing the right mode.
Default: dev hard sets -> eval/hard_results.jsonl and eval/hard_report.md. Metrics are computed in code, no LLM judge.
A safety-fallback refusal never counts as a correct refusal.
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

# The 52 plain questions through the current agent (run_eval.py scores the older single-call pipeline).
QUESTION_SETS = [
    ("questions", "questions.jsonl", "ask", "question", score_hard),
]


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    route = "--route" in argv
    heldout = "--heldout" in argv
    questions = "--questions" in argv
    prefix = "heldout" if heldout else "questions" if questions else "hard"
    sets = HELDOUT_SETS if heldout else QUESTION_SETS if questions else SETS
    results, out_rows = {}, []
    for label, fname, mode, text_key, scorer in sets:
        rows = []
        for row in _load(fname):
            st = agent.run(row[text_key] if text_key in row else row["situation"], None if route else mode)
            r = scorer(row, st)
            r.update(id=row["id"], mode_used=st["mode"], expected_mode=mode, verified=st["verified"],
                     retries=sum(1 for s in st["trace"] if s["node"] == "generate") - 1,
                     fell_back=_fell_back(st),
                     verify_errors=[s["error"] for s in st["trace"] if s["node"] == "verify" and not s.get("ok")],
                     answer=st["payload"]["answer"] or st["payload"]["refusal_reason"])
            rows.append(r)
            out_rows.append({"set": label, **r})
            print(f"{r['id']}: {'OK ' if r['correct'] else 'MISS'} got={r['got']} expected={r['expected']}"
                  f"{' missing=' + str(r['missing']) if r.get('missing') else ''}", flush=True)
        results[label] = rows

    (EVAL / f"{prefix}_results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out_rows) + "\n", encoding="utf-8")

    title = "Held-out-set" if heldout else "Plain-question (current agent)" if questions else "Hard-set"
    md = [f"# {title} results", "", f"Mode selection: {'router' if route else 'forced (correct mode given)'}", "",
          "| Set | Correct | Verified (quotes real) | Citation hits gold | Fell back to refusal |", "|---|---|---|---|---|"]
    for label, rows in results.items():
        cites = [r["citation_ok"] for r in rows if r["citation_ok"] is not None]
        md.append(f"| {label} | {sum(r['correct'] for r in rows)}/{len(rows)} | {sum(r['verified'] for r in rows)}/{len(rows)}"
                  f" | {sum(cites)}/{len(cites)} | {sum(r['fell_back'] for r in rows)} |")
    all_rows_ci = [r for rows in results.values() for r in rows]
    md += ["", f"Overall: {fmt_rate(sum(r['correct'] for r in all_rows_ci), len(all_rows_ci))}"]
    if route:
        all_rows = [r for rows in results.values() for r in rows]
        md += ["", f"Router accuracy: {sum(r['mode_used'] == r['expected_mode'] for r in all_rows)}/{len(all_rows)}"]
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
                md.append(f"- **{r['id']}** got {r['got']}, expected {r['expected']}{extra}{why}")
    (EVAL / f"{prefix}_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md[:12]))


if __name__ == "__main__":
    main()
