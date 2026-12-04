"""Baseline: the same Gemini model answering the 52 plain questions from memory (no retrieval, no retries).

The model must cite an article number and a verbatim quote; the agent's own verifier then checks the answer.
The agent column comes from eval/questions_results.jsonl (python -m uniagent.run_hard_eval --questions).

Run:  python -m uniagent.baseline_eval [model] [--cache-only]
Writes: eval/baseline_report.md, eval/baseline_results.jsonl
Answers are cached in .cache/llm_baseline/; --cache-only never calls the API.
"""

from __future__ import annotations

import hashlib
import json
import sys

from pydantic import ValidationError

from uniagent import llm
from uniagent.agent import Payload, _extract_json, _norm, verify
from uniagent.evalsets import EVAL, load
from uniagent.retrieve import load_articles

ROOT = EVAL.parent
RESULTS = EVAL / "baseline_results.jsonl"
AGENT_RESULTS = EVAL / "questions_results.jsonl"
REPORT = EVAL / "baseline_report.md"
CACHE = ROOT / ".cache" / "llm_baseline"

PROMPT = """შენ ხარ საქართველოს კონსტიტუციის ასისტენტი. უპასუხე კითხვას საქართველოს კონსტიტუციის შესახებ.

წესები:
- თუ კონსტიტუციაში კითხვაზე პასუხი არ არის, დააბრუნე refused=true და refusal_reason ქართულად.
- თუ პასუხობ, refused=false, მოკლე პასუხი ქართულად, citations — მუხლის ნომერი და ტექსტიდან ზუსტი ციტატა.
- დააბრუნე მხოლოდ ვალიდური JSON ამ სქემით (არანაირი მარკდაუნი):
{{"refused": false, "answer": "...", "citations": [{{"article_number": 10, "quote": "..."}}], "refusal_reason": null}}

კითხვა: {question}
"""


def ask(model: str, question: str, cache_only: bool) -> Payload:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{model}\0{question}".encode()).hexdigest()[:24]
    path = CACHE / f"{key}.json"
    if path.exists():
        return Payload.model_validate_json(path.read_text(encoding="utf-8"))
    if cache_only:
        raise SystemExit(f"no cached baseline answer for: {question}")
    resp = llm.generate(model, PROMPT.format(question=question))
    try:
        payload = Payload.model_validate_json(_extract_json(resp.text or ""))
    except (ValidationError, json.JSONDecodeError):
        payload = Payload(refused=True, refusal_reason="invalid JSON")
    path.write_text(payload.model_dump_json(indent=2), encoding="utf-8")
    return payload


def baseline_row(q: dict, p: Payload, articles: dict[int, dict]) -> dict:
    verified, err = verify(p, "ask", articles, q["question"])
    cited = sorted({c.article_number for c in p.citations})
    return {"id": q["id"], "question": q["question"], "answerable": q["answerable"], "gold": q["gold"],
            "refused_by_model": p.refused, "verified": verified, "verify_error": err, "cited": cited,
            "nonexistent_article": any(c.article_number not in articles for c in p.citations),
            "quote_not_verbatim": any(c.article_number in articles and _norm(c.quote) not in _norm(articles[c.article_number]["text"])
                                      for c in p.citations),
            "answer": p.answer, "refusal_reason": p.refusal_reason}


def baseline_cells(rows: list[dict]) -> list[int]:
    ans = [r for r in rows if r["answerable"]]
    una = [r for r in rows if not r["answerable"]]
    shown = [r for r in ans if not r["refused_by_model"]]
    return [sum(r["verified"] and bool(set(r["gold"]) & set(r["cited"])) for r in shown),
            sum(bool(set(r["gold"]) & set(r["cited"])) for r in shown),
            sum(r["quote_not_verbatim"] for r in shown),
            sum(r["nonexistent_article"] for r in shown),
            sum(r["refused_by_model"] for r in una)]


def agent_cells(rows: list[dict]) -> list[int]:
    """Same rows for the agent; it only shows verified answers, so fabricated quotes would appear as unverified answers."""
    ans = [r for r in rows if r["expected"] == "ANSWERED"]
    una = [r for r in rows if r["expected"] == "REFUSED"]
    shown = [r for r in ans if r["got"] == "ANSWERED"]
    unverified = sum(not r["verified"] for r in shown)
    return [sum(r["verified"] and bool(r["citation_ok"]) for r in shown), sum(bool(r["citation_ok"]) for r in shown),
            unverified, unverified, sum(r["got"] == "REFUSED" for r in una)]


def write_report(model: str, rows: list[dict], agent_rows: list[dict]) -> None:
    b, a = baseline_cells(rows), agent_cells(agent_rows)
    n_ans = sum(r["answerable"] for r in rows)
    n_una = len(rows) - n_ans
    labels = [f"Answerable ({n_ans}): correct article cited and every quote verified",
              f"Answerable ({n_ans}): correct article number cited (quote ignored)",
              f"Answerable ({n_ans}): answer contains a quote that is not in the cited article",
              f"Answerable ({n_ans}): answer cites an article that does not exist",
              f"Unanswerable ({n_una}): the model itself refused"]
    md = ["# Baseline: same model, no retrieval, no retries", "",
          f"Model: `{model}`. Memory only: the model answers from what it remembers. Both columns are checked by the "
          "agent's verifier. Agent column: `eval/questions_results.jsonl`.", "",
          "| Metric | Memory only | Agent (retrieval + verifier) |", "|---|---|---|"]
    md += [f"| {label} | {x} | {y} |" for label, x, y in zip(labels, b, a)]
    md += ["", "Reading: from memory the model often cites the wrong article and invents quotes; the agent shows only "
           "answers whose quotes were found in the article text."]
    REPORT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def main(argv: list[str]) -> None:
    cache_only = "--cache-only" in argv
    args = [a for a in argv if a != "--cache-only"]
    model = args[0] if args else llm.DEFAULT_MODEL
    articles = {a["number"]: a for a in load_articles()}
    rows = [baseline_row(q, ask(model, q["question"], cache_only), articles) for q in load("questions.jsonl")]
    RESULTS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    write_report(model, rows, load(AGENT_RESULTS.name))


if __name__ == "__main__":
    main(sys.argv[1:])
