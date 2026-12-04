"""One-shot grounded answer: retrieve → Gemini (structured JSON) → code verifier."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

from uniagent.retrieve import load_articles, retrieve

ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT / ".env"
CACHE_DIR = ROOT / ".cache" / "llm"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TOP_K = 5
MAX_VERIFY_RETRIES = 2
# Bump whenever the prompt changes, otherwise the disk cache would serve answers from the old prompt.
PROMPT_VERSION = "v4-false-premise"


class Citation(BaseModel):
    article_number: int
    quote: str = Field(min_length=1)


class AnswerPayload(BaseModel):
    refused: bool
    answer: str = ""
    citations: list[Citation] = Field(default_factory=list)
    refusal_reason: str | None = None

    @field_validator("answer", mode="before")
    @classmethod
    def _none_answer(cls, v: object) -> object:
        return "" if v is None else v


class AnswerResult(BaseModel):
    question: str
    payload: AnswerPayload
    verified: bool
    verify_error: str | None = None
    retrieved_articles: list[int]
    model: str
    from_cache: bool = False


def _articles_by_number() -> dict[int, dict]:
    return {a["number"]: a for a in load_articles()}


def verify_payload(payload: AnswerPayload, articles: dict[int, dict]) -> tuple[bool, str | None]:
    if payload.refused:
        if not payload.refusal_reason:
            return False, "refused=true but refusal_reason is empty"
        if payload.citations:
            return False, "refused answer must not include citations"
        return True, None
    if not payload.answer.strip():
        return False, "empty answer"
    if not payload.citations:
        return False, "answer must cite at least one article with a verbatim quote"
    for c in payload.citations:
        art = articles.get(c.article_number)
        if art is None:
            return False, f"article {c.article_number} does not exist"
        if c.quote not in art["text"]:
            return False, f"quote not found verbatim in article {c.article_number}"
    return True, None


def _context_block(hits: list[dict]) -> str:
    parts = []
    for h in hits:
        parts.append(f"მუხლი {h['article_number']}. {h['title']}\n{h['text']}")
    return "\n\n---\n\n".join(parts)


def _cache_path(model: str, question: str, article_ids: list[int]) -> Path:
    key = hashlib.sha256(
        f"{PROMPT_VERSION}\0{model}\0{question}\0{article_ids}".encode("utf-8")
    ).hexdigest()[:24]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{key}.json"


def _load_cache(path: Path) -> AnswerPayload | None:
    if not path.exists():
        return None
    try:
        return AnswerPayload.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValidationError, json.JSONDecodeError):
        return None


def _save_cache(path: Path, payload: AnswerPayload) -> None:
    path.write_text(payload.model_dump_json(indent=2), encoding="utf-8")


def _parse_json(text: str) -> AnswerPayload:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    return AnswerPayload.model_validate_json(text)


def build_prompt(question: str, context: str, retry_hint: str | None = None) -> str:
    hint = f"\nPrevious attempt failed verification: {retry_hint}. Fix quotes to match the source exactly.\n" if retry_hint else ""
    return f"""შენ ხარ საქართველოს კონსტიტუციის ასისტენტი. მხოლოდ მოწოდებულ მუხლებზე დაყრდნობით უპასუხე.

წესები:
- თუ კითხვაზე პასუხი მოწოდებულ მუხლებში არ არის, დააბრუნე refused=true და refusal_reason ქართულად.
- თუ კითხვა შეიცავს არასწორ ან მცდარ წინაპირობას, მაგრამ მოწოდებულ მუხლებში არის საპირისპირო ფაქტი, refused=false: ჯერ ცხადად გამოიხატე, რომ წინაპირობა არ შეესაბამება კონსტიტუციას, შემდეგ მიუთითე რა წერია მუხლში (არ გამოიყენო refused მხოლოდ იმიტომ, რომ კითხვა „რატომ“-ით დაიწყო).
- თუ პასუხობ, refused=false. პასუხი დაიწყე პირდაპირი პასუხით (დიახ / არა / კონკრეტული პირი, ვადა, რიცხვი). კითხვის ყველა ნაწილს ცალ-ცალკე მიუპასუხე (მაგ. „ვინ“ და „ვინ შედის შემადგენლობაში“ — ორივე).
- თუ კითხვა იწყება „შეიძლება თუ არა“ ან ეხება ვინმეს ნების გარეშე ჩარევას, ჯერ მოკლედ მიუპასუხე აკრძალვას (ჩვეულებრივ „არა“), შემდეგ ჩამოთვალე კანონით დაშვებული გამონაკლისები.
- შემდეგ ჩამოთვალე ყველა შესაბამისი სუბიექტი, პირობა, ვადა და რიცხვი მოწოდებულ მუხლიდან.
- პასუხი დაწერე საკუთარი სიტყვებით, მარტივი ქართულით. ციტატა არ გადაწერო პასუხში.
- თუ კონსტიტუცია კითხვას მხოლოდ ზოგადად პასუხობს (მაგ. ადგენს, რომ რაღაც „კანონით განისაზღვრება“), პირდაპირ თქვი, რომ კონსტიტუცია კონკრეტულს არ ჩამოთვლის და ზუსტად რას ადგენს.
- citations — მინიმუმ ერთი ციტატა ზუსტად ისე, როგორც ტექსტში წერია (არ შეცვალო). ციტატა იყოს მხოლოდ საჭირო წინადადება ან ფრაგმენტი, არა მთელი მუხლი.
- დააბრუნე მხოლოდ ვალიდური JSON ამ სქემით (არანაირი მარკდაუნი):
{{"refused": false, "answer": "...", "citations": [{{"article_number": 10, "quote": "..."}}], "refusal_reason": null}}
{hint}
კონტექსტი:
{context}

კითხვა: {question}
"""


def _call_gemini(model: str, question: str, context: str, retry_hint: str | None = None) -> AnswerPayload:
    from google import genai

    load_dotenv(ENV_PATH)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "PASTE_YOUR_KEY_HERE":
        raise RuntimeError("GEMINI_API_KEY missing in .env")
    client = genai.Client(api_key=api_key)
    prompt = build_prompt(question, context, retry_hint)
    response = _generate_with_limits(client, model, prompt)
    return _parse_json(response.text or "")


# Free tier allows 10 requests/minute on Flash-Lite: keep a safe gap between uncached calls
# and back off when the API still answers 429 / RESOURCE_EXHAUSTED.
# A paid key allows far more; set UNIAGENT_MIN_INTERVAL (seconds), e.g. 1.
MIN_SECONDS_BETWEEN_CALLS = float(os.getenv("UNIAGENT_MIN_INTERVAL", "6.5"))
_last_call_at = 0.0


def _generate_with_limits(client, model: str, prompt: str, config=None):
    global _last_call_at
    for attempt in range(6):
        wait = MIN_SECONDS_BETWEEN_CALLS - (time.time() - _last_call_at)
        if wait > 0:
            time.sleep(wait)
        _last_call_at = time.time()
        try:
            return client.models.generate_content(model=model, contents=prompt, config=config)
        except Exception as e:  # noqa: BLE001 - SDK raises several error types
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg or "UNAVAILABLE" in msg:
                time.sleep(15 * (attempt + 1))
                continue
            raise
    raise RuntimeError("Gemini kept returning rate-limit/unavailable errors")


def answer_question(question: str, model: str = DEFAULT_MODEL, use_cache: bool = True) -> AnswerResult:
    hits = retrieve(question, top_k=TOP_K)
    article_ids = [h["article_number"] for h in hits]
    articles = _articles_by_number()
    cache_path = _cache_path(model, question, article_ids)
    from_cache = False
    retry_hint: str | None = None
    payload: AnswerPayload | None = None

    if use_cache:
        payload = _load_cache(cache_path)
        if payload is not None:
            from_cache = True

    if payload is None:
        context = _context_block(hits)
        for attempt in range(MAX_VERIFY_RETRIES + 1):
            try:
                payload = _call_gemini(model, question, context, retry_hint)
                ok, err = verify_payload(payload, articles)
            except (ValidationError, json.JSONDecodeError) as e:
                payload = AnswerPayload(refused=True, refusal_reason="model returned invalid JSON")
                ok, err = False, f"invalid JSON from model: {type(e).__name__}"
            if ok:
                _save_cache(cache_path, payload)
                break
            retry_hint = err
            if attempt >= MAX_VERIFY_RETRIES:
                return AnswerResult(
                    question=question,
                    payload=payload,
                    verified=False,
                    verify_error=err,
                    retrieved_articles=article_ids,
                    model=model,
                    from_cache=False,
                )
    else:
        ok, err = verify_payload(payload, articles)
        if not ok:
            return AnswerResult(
                question=question,
                payload=payload,
                verified=False,
                verify_error=f"cached payload invalid: {err}",
                retrieved_articles=article_ids,
                model=model,
                from_cache=True,
            )

    return AnswerResult(
        question=question,
        payload=payload,
        verified=True,
        verify_error=None,
        retrieved_articles=article_ids,
        model=model,
        from_cache=from_cache,
    )


def _smoke_ids() -> list[str]:
    return ["q01", "q10", "q11", "q22", "u01", "u12", "u20"]


def smoke_test(model: str = DEFAULT_MODEL) -> int:
    qpath = ROOT / "eval" / "questions.jsonl"
    by_id = {}
    for line in qpath.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            by_id[row["id"]] = row

    failures = 0
    for qid in _smoke_ids():
        q = by_id[qid]
        print(f"\n--- {qid} ---", flush=True)
        try:
            res = answer_question(q["question"], model=model)
        except Exception as e:
            print(f"ERROR {type(e).__name__}: {e}")
            failures += 1
            continue
        print(f"verified={res.verified} cache={res.from_cache} top={res.retrieved_articles}")
        if res.payload.refused:
            print(f"REFUSED: {res.payload.refusal_reason}")
        else:
            print(res.payload.answer[:200])
            for c in res.payload.citations:
                print(f"  cite art {c.article_number}: {c.quote[:80]}...")
        if not res.verified:
            print(f"VERIFY: {res.verify_error}")
            failures += 1
        if q["answerable"]:
            gold = set(q["gold"])
            cited = {c.article_number for c in res.payload.citations}
            if res.payload.refused or not gold.intersection(cited):
                print(f"WARN: expected gold in citations {gold}, got {cited}")
        elif not res.payload.refused:
            print("WARN: unanswerable but model answered")
    return failures


def main(argv: list[str] | None = None) -> None:
    argv = argv or sys.argv[1:]
    if argv and argv[0] == "smoke":
        model = argv[1] if len(argv) > 1 else DEFAULT_MODEL
        fails = smoke_test(model)
        raise SystemExit(fails)
    if not argv:
        print("usage: python -m uniagent.answer smoke [model]", file=sys.stderr)
        raise SystemExit(2)
    res = answer_question(" ".join(argv))
    print(res.model_dump_json(indent=2))


if __name__ == "__main__":
    main()