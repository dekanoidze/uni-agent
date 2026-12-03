"""Paired comparison of two result files (baseline vs candidate) on the same items.

Run: python -m uniagent.compare_runs eval/baselines/v7_dev.jsonl eval/hard_results.jsonl [out.md]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from uniagent.stats import fmt_rate, mcnemar_exact

ROOT = Path(__file__).resolve().parents[2]


def _load(path: str) -> dict[str, dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: r for r in rows}


def compare(base: dict[str, dict], cand: dict[str, dict]) -> list[str]:
    ids = [i for i in base if i in cand]
    only_base = [i for i in ids if base[i]["correct"] and not cand[i]["correct"]]
    only_cand = [i for i in ids if cand[i]["correct"] and not base[i]["correct"]]
    kb = sum(base[i]["correct"] for i in ids)
    kc = sum(cand[i]["correct"] for i in ids)
    p = mcnemar_exact(len(only_base), len(only_cand))
    return [
        f"Items compared: {len(ids)}",
        f"- baseline: {fmt_rate(kb, len(ids))}",
        f"- candidate: {fmt_rate(kc, len(ids))}",
        f"- fixed by candidate: {len(only_cand)} {only_cand}",
        f"- broken by candidate: {len(only_base)} {only_base}",
        f"- paired exact p-value: {p:.3f} (below 0.05 would suggest a real difference; with this few items it rarely is)",
    ]


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    lines = compare(_load(argv[0]), _load(argv[1]))
    text = "\n".join(["# Paired comparison", "", *lines]) + "\n"
    if len(argv) > 2:
        Path(argv[2]).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
