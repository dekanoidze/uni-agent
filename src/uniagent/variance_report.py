"""Compare two hard-set runs item by item: how often does the same input give the same verdict?

Run: python -m uniagent.variance_report eval/hard_results_run1.jsonl eval/hard_results_run2.jsonl
Writes eval/variance_report.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(path: str) -> dict[str, dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: r for r in rows}


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    a, b = _load(argv[0]), _load(argv[1])
    ids = [i for i in a if i in b]
    same_verdict = [i for i in ids if a[i]["got"] == b[i]["got"]]
    same_correct = [i for i in ids if a[i]["correct"] == b[i]["correct"]]
    flips = [i for i in ids if a[i]["correct"] != b[i]["correct"]]
    md = [
        "# Run-to-run variance (temperature 0, cache bypassed on the second run)", "",
        f"Items compared: {len(ids)}",
        f"- run 1 correct: {sum(a[i]['correct'] for i in ids)}/{len(ids)}",
        f"- run 2 correct: {sum(b[i]['correct'] for i in ids)}/{len(ids)}",
        f"- same verdict/outcome both runs: {len(same_verdict)}/{len(ids)}",
        f"- same correct/incorrect status: {len(same_correct)}/{len(ids)}",
        "", "Items whose correctness flipped between runs:",
    ]
    md += [f"- {i}: run 1 {'OK' if a[i]['correct'] else 'MISS'} ({a[i]['got']}), run 2 {'OK' if b[i]['correct'] else 'MISS'} ({b[i]['got']})"
           for i in flips] or ["- none"]
    (ROOT / "eval" / "variance_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
