from uniagent.answer import AnswerPayload, Citation, verify_payload
from uniagent.ingest import build


def test_verify_refusal():
    articles = {a["number"]: a for a in build()["articles"]}
    ok, err = verify_payload(
        AnswerPayload(refused=True, refusal_reason="კონსტიტუცია არ გამოდის"),
        articles,
    )
    assert ok and err is None


def test_verify_quote_must_be_verbatim():
    articles = {a["number"]: a for a in build()["articles"]}
    art10 = articles[10]["text"]
    snippet = art10.split(".")[0][:40]
    ok, _ = verify_payload(
        AnswerPayload(
            refused=False,
            answer="ტესტი",
            citations=[Citation(article_number=10, quote=snippet)],
        ),
        articles,
    )
    assert ok
    ok2, err2 = verify_payload(
        AnswerPayload(
            refused=False,
            answer="ტესტი",
            citations=[Citation(article_number=10, quote="ეს ციტატა არ არსებობს xyz")],
        ),
        articles,
    )
    assert not ok2 and "not found" in (err2 or "")