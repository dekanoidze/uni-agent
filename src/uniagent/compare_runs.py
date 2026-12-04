"""Paired comparison of two result files (baseline vs candidate) on the same items.

Run: python -m uniagent.compare_runs eval/baselines/v7_dev.jsonl eval/hard_results.jsonl [out.md]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from uniagent.stats import fmt_rate, mcnemar_exact

ROOT = Path(__file__).resolve().parents[2]
USAGE = "usage: python -m uniagent.compare_runs BASELINE.jsonl CANDIDATE.jsonl [out.md]"


def _load(path: str) -> dict[str, dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: r for r in rows}


def warnings(base: dict[str, dict], cand: dict[str, dict]) -> list[str]:
    """Reasons the paired numbers may not mean what they seem: items missing on one side, or the same id with different text."""
    out = []
    only_b = sorted(set(base) - set(cand))
    only_c = sorted(set(cand) - set(base))
    if only_b:
        out.append(f"only in baseline (not compared): {len(only_b)} {only_b[:10]}{' ...' if len(only_b) > 10 else ''}")
    if only_c:
        out.append(f"only in candidate (not compared): {len(only_c)} {only_c[:10]}{' ...' if len(only_c) > 10 else ''}")
    changed = [i for i in base if i in cand and base[i].get("text") and cand[i].get("text") and base[i]["text"] != cand[i]["text"]]
    if changed:
        out.append(f"same id but different item text (the item was edited): {changed}")
    errors = [i for i in base if i in cand and "ERROR" in (base[i].get("got"), cand[i].get("got"))]
    if errors:
        out.append(f"run errors on one side (counted as wrong): {errors}")
    if not set(base) & set(cand):
        out.append("no common items: these files are from different sets")
    return out


def compare(base: dict[str, dict], cand: dict[str, dict]) -> list[str]:
    ids = [i for i in base if i in cand]
    only_base = [i for i in ids if base[i]["correct"] and not cand[i]["correct"]]
    only_cand = [i for i in ids if cand[i]["correct"] and not base[i]["correct"]]
    kb = sum(base[i]["correct"] for i in ids)
    kc = sum(cand[i]["correct"] for i in ids)
    p = mcnemar_exact(len(only_base), len(only_cand))
    verdict_only = [i for i in ids if base[i]["correct"] == cand[i]["correct"] and base[i].get("got") != cand[i].get("got")]
    lines = [
        f"Items compared: {len(ids)}",
        f"- baseline: {fmt_rate(kb, len(ids))}",
        f"- candidate: {fmt_rate(kc, len(ids))}",
        f"- fixed by candidate: {len(only_cand)} {only_cand}",
        f"- broken by candidate: {len(only_base)} {only_base}",
        f"- output changed but correctness did not: {len(verdict_only)} {verdict_only}",
        f"- paired exact p-value: {p:.3f} (below 0.05 would suggest a real difference; with this few items it rarely is)",
    ]
    warn = warnings(base, cand)
    if warn:
        lines += ["", "WARNINGS:"] + [f"- {w}" for w in warn]
    return lines


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)
    lines = compare(_load(argv[0]), _load(argv[1]))
    text = "\n".join(["# Paired comparison", "", *lines]) + "\n"
    if len(argv) > 2:
        Path(argv[2]).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
