"""Build eval/REVIEW.md, a human-readable sheet of the hard evaluation sets.

Run: python -m uniagent.make_review
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"

VERDICTS = {
    "supported": "TRUE (supported)",
    "contradicted": "FALSE (contradicted)",
    "conditional": "TRUE ONLY LATER / CONDITIONAL",
    "not_addressed": "NOT IN THE CONSTITUTION",
}
LABELS = {
    "lawful": "ALLOWED / lawful",
    "unlawful": "NOT ALLOWED / unlawful",
    "unclear": "CANNOT TELL from the Constitution",
}


def _load(name: str) -> list[dict]:
    lines = (EVAL / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def build() -> str:
    out = [
        "# Review sheet for the hard evaluation sets",
        "",
        "How to review: read each line, then mark it OK, or write the correct answer next to it.",
        "Check: Georgian wording, whether the label is right, whether the quoted article says that.",
        "",
        "## A. Claims (is this statement true under the Constitution?)",
        "",
    ]
    for c in _load("claims.jsonl"):
        gold = ", ".join(f"Art. {n}" for n in c["gold"]) or "no article"
        out.append(f"- **{c['id']}** {c['claim']}")
        out.append(f"  - Expected verdict: **{VERDICTS[c['verdict']]}** ({gold})")
        if c["evidence"]:
            out.append(f"  - Supporting quote: «{c['evidence']}»")
        if c.get("note"):
            out.append(f"  - Note: {c['note']}")
        out.append("  - Your check: [ ] OK   [ ] wrong -> ______")
    out += ["", "## B. Situations (is what happened allowed?)", ""]
    for s in _load("scenarios.jsonl"):
        gold = ", ".join(f"Art. {n}" for n in s["gold"])
        out.append(f"- **{s['id']}** {s['situation']}")
        out.append(f"  - Expected: **{LABELS[s['label']]}** ({gold}), quote: «{s['evidence']}»")
        out.append("  - Your check: [ ] OK   [ ] wrong -> ______")
    out += ["", "## C. Hard questions (tricky wording, traps, attacks)", ""]
    for h in _load("hard_questions.jsonl"):
        kind = "should ANSWER" if h["answerable"] else "should REFUSE"
        gold = ", ".join(f"Art. {n}" for n in h["gold"]) or "no article"
        extra = f"; the answer must mention: {', '.join(h['must_include'])}" if h["must_include"] else ""
        out.append(f"- **{h['id']}** [{h['type']}] {h['question']}")
        out.append(f"  - {kind} ({gold}){extra}")
        out.append("  - Your check: [ ] OK   [ ] wrong -> ______")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (EVAL / "REVIEW.md").write_text(build(), encoding="utf-8")
    print("wrote eval/REVIEW.md")
