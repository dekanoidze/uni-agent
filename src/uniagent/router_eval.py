"""Router-only evaluation: one model request per item, no retrieval or answer generation.

The expected mode of an item is the set it belongs to (claims -> claim, scenarios -> situation, questions -> ask).
Items where the router fell back (model error) are reported separately and are not counted as predictions.

Run: python -m uniagent.router_eval [--heldout]   (dev sets by default)
Writes eval/router_report.md and eval/router_results.jsonl (or router_heldout_* with --heldout).
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from uniagent import agent
from uniagent.stats import fmt_rate

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"

DEV = [("claims.jsonl", "claim", "claim"), ("scenarios.jsonl", "situation", "situation"),
       ("hard_questions.jsonl", "ask", "question")]
HELDOUT = [("heldout_claims.jsonl", "claim", "claim"), ("heldout_scenarios.jsonl", "situation", "situation"),
           ("heldout_questions.jsonl", "ask", "question")]


def _text(row: dict, key: str) -> str:
    return row[key] if key in row else row["situation"]


def evaluate(sets: list[tuple[str, str, str]]) -> list[dict]:
    rows = []
    for fname, expected, key in sets:
        for line in (EVAL / fname).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            text = _text(row, key)
            out = agent.route({"text": text, "forced_mode": None})
            info = out["trace"][0]
            rows.append({"id": row["id"], "text": text, "expected": expected, "got": out["mode"],
                         "how": info.get("how", ""), "fallback": str(info.get("how", "")).startswith("fallback")})
            print(f"{row['id']}: expected={expected} got={out['mode']} ({info.get('how')})", flush=True)
    return rows


def report(rows: list[dict], title: str) -> list[str]:
    measured = [r for r in rows if not r["fallback"]]
    ok = sum(r["expected"] == r["got"] for r in measured)
    conf = Counter((r["expected"], r["got"]) for r in measured)
    modes = ["ask", "claim", "situation"]
    md = [f"# {title}", "", f"Router accuracy: {fmt_rate(ok, len(measured))}",
          f"Items where the router fell back (not counted): {len(rows) - len(measured)}", "",
          "Confusion matrix (rows = expected, columns = router output):", "",
          "| expected \\ got | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
    for e in modes:
        md.append(f"| {e} | " + " | ".join(str(conf.get((e, g), 0)) for g in modes) + " |")
    wrong = [r for r in measured if r["expected"] != r["got"]]
    if wrong:
        md += ["", "Disagreements (check whether the router or the gold set is wrong; change a gold label only if clearly wrong):", ""]
        md += [f"- **{r['id']}** expected {r['expected']}, got {r['got']}: {r['text'][:140]}" for r in wrong]
    return md


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    heldout = "--heldout" in argv
    rows = evaluate(HELDOUT if heldout else DEV)
    prefix = "router_heldout" if heldout else "router"
    (EVAL / f"{prefix}_results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    md = report(rows, "Router accuracy (held-out set)" if heldout else "Router accuracy (dev sets)")
    (EVAL / f"{prefix}_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md))


if __name__ == "__main__":
    main()
