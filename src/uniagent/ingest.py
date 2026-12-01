"""Turn the official Matsne PDF of the Georgian Constitution into clean article records.

Run:  python -m uniagent.ingest
Output: data/processed/articles.json

Design notes (see docs/02-idea-brainstorm.md, "Corpus check"):
- One record per article (მუხლი), with numbered paragraphs kept separately so answers can
  cite "Article 26, paragraph 3".
- Noise removed: page footers, "-- N of M --" markers, repeated amendment footer lines,
  stray '#' footnote symbols, and the signature block after the last article.
- The amendment lines are not discarded blindly: the distinct dates are stored as metadata.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = ROOT / "data" / "raw" / "Georgian_constitution.pdf"
OUT_PATH = ROOT / "data" / "processed" / "articles.json"

SOURCE = {
    "title": "საქართველოს კონსტიტუცია",
    "publisher": "Legislative Herald of Georgia (Matsne)",
    "document_code": "010.010.000.01.001.000.116",
    "url": "https://matsne.gov.ge/ka/document/view/30346",
}

# --- noise patterns -------------------------------------------------------------------
FOOTER_RE = re.compile(r"^http://www\.matsne\.gov\.ge\b")
PAGE_MARK_RE = re.compile(r"^--\s*\d+\s+of\s+\d+\s*--$")
AMENDMENT_RE = re.compile(r"კონსტიტუციური კანონი\s*№.*ვებგვერდი,\s*(\d{2})\.(\d{2})\.(\d{4})")
HASH_TAIL_RE = re.compile(r"(\s*#)+\s*$")
SIGNATURE_RE = re.compile(r"^საქართველოს სახელმწიფოს მეთაური")

# --- structure patterns ---------------------------------------------------------------
CHAPTER_RE = re.compile(r"^თავი\s+(\S+)\.\s*(.*)$")
ARTICLE_RE = re.compile(r"^მუხლი\s+(\d+)\.\s*(.*)$")
PARAGRAPH_RE = re.compile(r"^(\d{1,2})\.\s+(.*)$")

# A wrapped article title is detected two ways:
# 1. it ends with a comma or conjunction (Article 26), or
# 2. its PDF line is nearly full width (the PDF wraps at about 85 to 92 characters), so the
#    title very likely continues on the next line (Articles 8, 15, 17, 18).
TITLE_CONTINUES_RE = re.compile(r"(,|\sდა|\sან)$")
FULL_WIDTH_LINE = 70


def title_continues(line: str) -> bool:
    return bool(TITLE_CONTINUES_RE.search(line)) or len(line) >= FULL_WIDTH_LINE


@dataclass
class Article:
    number: int
    title: str
    chapter_number: str
    chapter_title: str
    paragraphs: list[dict] = field(default_factory=list)  # {"n": int|None, "text": str}

    def full_text(self) -> str:
        return "\n".join(
            (f"{p['n']}. {p['text']}" if p["n"] is not None else p["text"])
            for p in self.paragraphs
        )

    def to_dict(self) -> dict:
        return {
            "id": f"art-{self.number}",
            "number": self.number,
            "title": self.title,
            "chapter_number": self.chapter_number,
            "chapter_title": self.chapter_title,
            "paragraphs": self.paragraphs,
            "text": self.full_text(),
        }


def extract_lines(pdf_path: Path = PDF_PATH) -> list[str]:
    reader = PdfReader(str(pdf_path))
    lines: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        lines.extend(text.splitlines())
    return lines


def clean_lines(raw: list[str]) -> tuple[list[str], list[str]]:
    """Drop noise lines. Returns (clean_lines, amendment_dates_iso)."""
    clean: list[str] = []
    dates: set[str] = set()
    for line in raw:
        s = line.strip().replace("\u00a0", " ")
        if not s:
            continue
        if FOOTER_RE.match(s) or PAGE_MARK_RE.match(s):
            continue
        m = AMENDMENT_RE.search(s)
        if m:
            d, mth, y = m.groups()
            dates.add(f"{y}-{mth}-{d}")
            continue
        if SIGNATURE_RE.match(s):
            break  # everything after is the signature block
        s = HASH_TAIL_RE.sub("", s).strip()
        if not s or set(s) <= {"#", " "}:
            continue
        clean.append(s)
    return clean, sorted(dates)


def _join(parts: list[str]) -> str:
    """Join hard-wrapped PDF lines. A trailing hyphen means a hyphenated compound."""
    out = ""
    for part in parts:
        if not out:
            out = part
        elif out.endswith("-"):
            out += part
        else:
            out += " " + part
    return out.strip()


def parse_articles(lines: list[str]) -> list[Article]:
    articles: list[Article] = []
    chapter_number, chapter_title = "", ""
    current: Article | None = None
    title_parts: list[str] = []
    title_open = False
    para_n: int | None = None
    para_lines: list[str] = []

    def flush_paragraph() -> None:
        nonlocal para_lines, para_n
        if current is not None and para_lines:
            current.paragraphs.append({"n": para_n, "text": _join(para_lines)})
        para_lines, para_n = [], None

    def close_title() -> None:
        nonlocal title_open
        if current is not None and title_open:
            current.title = _join(title_parts)
        title_open = False

    for line in lines:
        ch = CHAPTER_RE.match(line)
        if ch and (current is None or not title_open):
            flush_paragraph()
            close_title()
            chapter_number, chapter_title = ch.group(1), ch.group(2).strip()
            continue

        art = ARTICLE_RE.match(line)
        if art:
            flush_paragraph()
            close_title()
            current = Article(
                number=int(art.group(1)),
                title="",
                chapter_number=chapter_number,
                chapter_title=chapter_title,
            )
            articles.append(current)
            title_parts = [art.group(2).strip()]
            title_open = True
            if not title_continues(line):
                close_title()
            continue

        if current is None:
            continue  # preamble

        if title_open:
            if PARAGRAPH_RE.match(line):
                close_title()  # title ended exactly at a line end; fall through to the body
            else:
                title_parts.append(line)
                if not title_continues(line):
                    close_title()
                continue

        pm = PARAGRAPH_RE.match(line)
        if pm:
            flush_paragraph()
            para_n = int(pm.group(1))
            para_lines = [pm.group(2)]
        else:
            para_lines.append(line)

    flush_paragraph()
    close_title()
    return articles


def build() -> dict:
    raw = extract_lines()
    lines, amendment_dates = clean_lines(raw)
    articles = parse_articles(lines)
    return {
        "source": {**SOURCE, "amendment_dates": amendment_dates, "pdf": PDF_PATH.name},
        "articles": [a.to_dict() for a in articles],
    }


def main() -> None:
    data = build()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    n = len(data["articles"])
    chapters = {a["chapter_number"] for a in data["articles"]}
    print(f"wrote {OUT_PATH} | articles={n} chapters={len(chapters)} "
          f"amendments={data['source']['amendment_dates']}")


if __name__ == "__main__":
    main()
