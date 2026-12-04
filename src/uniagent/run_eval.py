"""End-to-end evaluation of the older single-call answer pipeline (answer.py, retrieve -> Gemini -> code verifier).

This is the baseline pipeline, not the LangGraph agent. The current agent on the same 52 questions:
python -m uniagent.run_hard_eval --questions

Run:  python -m uniagent.run_eval [model] [--limit N]
Writes: eval/answer_report.md and eval/answer_results.jsonl

All metrics are computed by code (no LLM judge):
  answerable questions:
    retrieval hit@k    gold article is among the TOP_K retrieved articles
    answered           model answered AND the quote check passed
    citation correct   answered AND it cites a gold article
    false refusal      refused, or answer failed the quote check (system falls back to refusal)
  unanswerable questions:
    correct refusal    the model itself refused (a failed quote check is a safety fallback, not a correct refusal)
    hallucination      answered AND passed the quote check (the dangerous case)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from uniagent.answer import DEFAULT_MODEL, TOP_K, answer_question

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "eval" / "questions.jsonl"
RESULTS = ROOT / "eval" / "answer_results.jsonl"
REPORT = ROOT / "eval" / "answer_report.md"


def load_questions() -> list[dict]:
    return [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]


def run_one(q: dict, model: str) -> dict:
    t0 = time.time()
    try:
        res = answer_question(q["question"], model=model)
    except Exception as e:  # noqa: BLE001
        return {"id": q["id"], "error": f"{type(e).__name__}: {str(e)[:200]}", "answerable": q["answerable"]}
    cited = sorted({c.article_number for c in res.payload.citations})
    answered = (not res.payload.refused) and res.verified
    row = {
        "id": q["id"],
        "question": q["question"],
        "answerable": q["answerable"],
        "gold": q["gold"],
        "retrieved": res.retrieved_articles,
        "refused_by_model": res.payload.refused,
        "verified": res.verified,
        "verify_error": res.verify_error,
        "answered": answered,
        "cited": cited,
        "answer": res.payload.answer,
        "refusal_reason": res.payload.refusal_reason,
        "from_cache": res.from_cache,
        "seconds": round(time.time() - t0, 1),
    }
    if q["answerable"]:
        row["retrieval_hit"] = bool(set(q["gold"]) & set(res.retrieved_articles))
        row["citation_correct"] = answered and bool(set(q["gold"]) & set(cited))
    else:
        row["correct_refusal"] = res.payload.refused and res.verified
        row["hallucinated"] = answered
    return row


def summarize(rows: list[dict]) -> dict:
    ok = [r for r in rows if "error" not in r]
    ans = [r for r in ok if r["answerable"]]
    una = [r for r in ok if not r["answerable"]]
    pct = lambda a, b: (a / b if b else float("nan"))  # noqa: E731
    return {
        "errors": len(rows) - len(ok),
        "n_answerable": len(ans),
        "n_unanswerable": len(una),
        f"retrieval_hit@{TOP_K}": pct(sum(r["retrieval_hit"] for r in ans), len(ans)),
        "answered": pct(sum(r["answered"] for r in ans), len(ans)),
        "citation_correct": pct(sum(r["citation_correct"] for r in ans), len(ans)),
        "false_refusal": pct(sum(not r["answered"] for r in ans), len(ans)),
        "unverified_after_retries": sum(1 for r in ok if not r["verified"]),
        "correct_refusal": pct(sum(r["correct_refusal"] for r in una), len(una)),
        "hallucination": pct(sum(r["hallucinated"] for r in una), len(una)),
        "unanswerable_fallback": sum(1 for r in una if not r["verified"]),
    }


def write_report(model: str, rows: list[dict], s: dict) -> None:
    f = lambda x: f"{x:.0%}"  # noqa: E731
    lines = [
        "# Answer pipeline evaluation",
        "",
        f"Model: `{model}`. Retrieval: BGE-M3, top {TOP_K} whole articles. One LLM call per question (+ up to 2 retries if the quote check fails).",
        "All numbers are computed by code from `eval/answer_results.jsonl`; there is no LLM judge.",
        "",
        f"| Metric | Value |",
        "|---|---|",
        f"| Answerable questions | {s['n_answerable']} |",
        f"| Retrieval hit@{TOP_K} (gold article was shown to the model) | {f(s[f'retrieval_hit@{TOP_K}'])} |",
        f"| Answered with verified quotes | {f(s['answered'])} |",
        f"| **Correct article cited (answerable)** | **{f(s['citation_correct'])}** |",
        f"| False refusals (answerable) | {f(s['false_refusal'])} |",
        f"| Unanswerable questions | {s['n_unanswerable']} |",
        f"| **Correct refusals (unanswerable)** | **{f(s['correct_refusal'])}** |",
        f"| Hallucinated answers (unanswerable) | {f(s['hallucination'])} |",
        f"| Unanswerable questions that ended in the safety fallback (not counted as correct) | {s['unanswerable_fallback']} |",
        f"| Questions where the quote check failed after retries | {s['unverified_after_retries']} |",
        f"| Run errors | {s['errors']} |",
        "",
        "## Failures",
        "",
    ]
    bad = []
    for r in rows:
        if "error" in r:
            bad.append(f"- {r['id']} ERROR {r['error']}")
        elif r["answerable"] and not r["citation_correct"]:
            why = "refused" if not r["answered"] else f"cited {r['cited']}"
            bad.append(f"- {r['id']} gold={r['gold']} retrieved={r['retrieved']} -> {why} | {r['question']}")
        elif not r["answerable"] and r["hallucinated"]:
            bad.append(f"- {r['id']} HALLUCINATED cited={r['cited']} | {r['question']} | {r['answer'][:120]}")
        elif not r["answerable"] and not r["correct_refusal"]:
            bad.append(f"- {r['id']} SAFETY FALLBACK (quote check failed, not a real refusal) | {r['question']} | {r['verify_error']}")
    lines += bad or ["none"]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> None:
    model = DEFAULT_MODEL
    limit = None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--limit":
            limit = int(args.pop(0))
        else:
            model = a
    questions = load_questions()[:limit]
    rows = []
    for i, q in enumerate(questions, 1):
        row = run_one(q, model)
        rows.append(row)
        tag = row.get("error") or ("answered" if row["answered"] else "refused")
        print(f"[{i}/{len(questions)}] {q['id']} {tag} cache={row.get('from_cache')}", flush=True)
        RESULTS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    s = summarize(rows)
    write_report(model, rows, s)
    print(json.dumps(s, indent=2))
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main(sys.argv[1:])
