"""Baseline: the SAME Gemini model, but no retrieval and no retry loop.

The model must answer from memory and cite an article number + verbatim quote.
The same code verifier then checks the quote against the real Constitution text, so
the numbers are comparable with eval/answer_report.md.

Run:  python -m uniagent.baseline_eval [model] [--cache-only]
Writes: eval/baseline_report.md, eval/baseline_results.jsonl

The pipeline column is computed from eval/answer_results.jsonl (same row
definitions as the baseline column). --cache-only never calls the API: a
question missing from the cache keeps its previous baseline_results.jsonl row.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from pydantic import ValidationError

from uniagent import answer as A
from uniagent.run_eval import load_questions, summarize

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "eval" / "baseline_results.jsonl"
ANSWER_RESULTS = ROOT / "eval" / "answer_results.jsonl"
REPORT = ROOT / "eval" / "baseline_report.md"
CACHE = ROOT / ".cache" / "llm_baseline"

PROMPT = """შენ ხარ საქართველოს კონსტიტუციის ასისტენტი. უპასუხე კითხვას საქართველოს კონსტიტუციის შესახებ.

წესები:
- თუ კონსტიტუციაში კითხვაზე პასუხი არ არის, დააბრუნე refused=true და refusal_reason ქართულად.
- თუ პასუხობ, refused=false, მოკლე პასუხი ქართულად, citations — მუხლის ნომერი და ტექსტიდან ზუსტი ციტატა.
- დააბრუნე მხოლოდ ვალიდური JSON ამ სქემით (არანაირი მარკდაუნი):
{{"refused": false, "answer": "...", "citations": [{{"article_number": 10, "quote": "..."}}], "refusal_reason": null}}

კითხვა: {question}
"""


def cache_path(model: str, question: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{model}\0{question}".encode()).hexdigest()[:24]
    return CACHE / f"{digest}.json"


def load_cached(model: str, question: str) -> A.AnswerPayload | None:
    path = cache_path(model, question)
    if not path.exists():
        return None
    return A.AnswerPayload.model_validate_json(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ask(client, model: str, question: str) -> A.AnswerPayload:
    cached = load_cached(model, question)
    if cached is not None:
        return cached
    resp = A._generate_with_limits(client, model, PROMPT.format(question=question))
    try:
        payload = A._parse_json(resp.text or "")
    except (ValidationError, json.JSONDecodeError):
        payload = A.AnswerPayload(refused=True, refusal_reason="invalid JSON")
    cache_path(model, question).write_text(payload.model_dump_json(indent=2), encoding="utf-8")
    return payload


def row_from_payload(q: dict, payload: A.AnswerPayload, articles: dict, seconds: float) -> dict:
    verified, err = A.verify_payload(payload, articles)
    answered = (not payload.refused) and verified
    cited = sorted({c.article_number for c in payload.citations})
    row = {
        "id": q["id"], "question": q["question"], "answerable": q["answerable"], "gold": q["gold"],
        "retrieved": [], "refused_by_model": payload.refused, "verified": verified, "verify_error": err,
        "answered": answered, "cited": cited, "answer": payload.answer,
        "refusal_reason": payload.refusal_reason, "from_cache": False, "seconds": seconds,
    }
    if q["answerable"]:
        row["retrieval_hit"] = False
        row["citation_correct"] = answered and bool(set(q["gold"]) & set(cited))
    else:
        row["correct_refusal"] = not answered
    return row


def _usable(rows: list[dict]) -> list[dict]:
    return [r for r in rows if "error" not in r]


def comparison_cells(rows: list[dict]) -> list[str]:
    """Six pipeline/baseline cells, same definitions on either result file."""
    ok = _usable(rows)
    s = summarize(rows)
    ans = [r for r in ok if r["answerable"]]
    una = [r for r in ok if not r["answerable"]]
    pct = lambda x: f"{x:.0%}"  # noqa: E731
    unverified_answer = [r for r in ans if not r["verified"] and not r["refused_by_model"]]
    right_number = sum(1 for r in ans if set(r.get("gold") or []) & set(r.get("cited") or []))
    missing_article = sum(1 for r in ans if str(r.get("verify_error") or "").endswith("does not exist"))
    self_refused = sum(1 for r in una if r.get("refused_by_model"))
    blocked_quote = len(una) - self_refused - sum(1 for r in una if r.get("answered"))
    n_ans = len(ans)
    n_una = len(una)
    right_pct = right_number / n_ans if n_ans else float("nan")
    return [
        pct(s["citation_correct"]),
        f"{right_number} of {n_ans} ({right_pct:.0%})",
        f"{len(unverified_answer) - missing_article} of {n_ans}",
        f"{missing_article} of {n_ans}",
        f"{self_refused} of {n_una}",
        str(blocked_quote),
    ]


def write_comparison_report(model: str, rows: list[dict]) -> None:
    pipeline_rows = read_jsonl(ANSWER_RESULTS)
    if not pipeline_rows:
        raise SystemExit(f"missing {ANSWER_RESULTS}; run python -m uniagent.run_eval first")
    left = comparison_cells(rows)
    right = comparison_cells(pipeline_rows)
    n_una = sum(1 for r in _usable(rows) if not r["answerable"])
    lines = [
        "# Baseline: same model, no retrieval, no retries",
        "",
        f"Model: `{model}`. The model answers from memory. The same code verifier checks its quotes.",
        "Pipeline column is computed from `eval/answer_results.jsonl`.",
        "",
        "| Metric (answerable questions unless noted) | Baseline (memory only) | Pipeline (retrieval + verifier) |",
        "|---|---|---|",
        f"| Correct article cited AND quote verified | {left[0]} | {right[0]} |",
        f"| Cites the correct article number (ignoring the quote) | {left[1]} | {right[1]} |",
        f"| Quotes that are not verbatim in the cited article | {left[2]} | {right[2]} |",
        f"| Cites an article that does not exist | {left[3]} | {right[3]} |",
        f"| Unanswerable ({n_una}): model itself refused | {left[4]} | {right[4]} |",
        f"| Unanswerable ({n_una}): answered with a made-up quote (blocked only by the check) | {left[5]} | {right[5]} |",
        "",
        "Reading: from memory the model is unreliable on WHICH article and fabricates quotes.",
        "Counting a failed quote check as a refusal makes the baseline's refusal rate look better than it is, so the 'itself refused' row is the honest one.",
        "",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> None:
    cache_only = "--cache-only" in argv
    args = [a for a in argv if a != "--cache-only"]
    model = args[0] if args else A.DEFAULT_MODEL
    client = None
    if not cache_only:
        from google import genai

        load_dotenv(A.ENV_PATH)
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    articles = A._articles_by_number()
    previous = {r["id"]: r for r in read_jsonl(RESULTS)} if cache_only else {}
    rows = []
    for i, q in enumerate(load_questions(), 1):
        cached = load_cached(model, q["question"])
        if cached is not None:
            t0 = time.time()
            row = row_from_payload(q, cached, articles, round(time.time() - t0, 1))
            print(f"[{i}] {q['id']} cache answered={row['answered']} verified={row['verified']}", flush=True)
        elif cache_only and q["id"] in previous:
            row = previous[q["id"]]
            print(f"[{i}] {q['id']} kept previous row (no cache for this wording; no API call)", flush=True)
        else:
            if client is None:
                raise SystemExit(f"no baseline cache for {q['id']} and --cache-only forbids API calls")
            t0 = time.time()
            payload = ask(client, model, q["question"])
            row = row_from_payload(q, payload, articles, round(time.time() - t0, 1))
            print(f"[{i}] {q['id']} answered={row['answered']} verified={row['verified']}", flush=True)
        rows.append(row)
        RESULTS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    s = summarize(rows)
    write_comparison_report(model, rows)
    print(json.dumps(s, indent=2))
    print("wrote", REPORT)


if __name__ == "__main__":
    main(sys.argv[1:])
