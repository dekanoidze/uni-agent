"""Run-to-run variance: the same agent and items run several times; how much does the result move?

Run: python -m uniagent.variance_report RUN1.jsonl RUN2.jsonl [RUN3.jsonl ...] [--out eval/variance_report.md]
                                        [--title "v10 dev, cache bypassed"]
Without --out the report is only printed, so an existing report is never overwritten by accident.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from uniagent.stats import fmt_rate

USAGE = ('usage: python -m uniagent.variance_report RUN1.jsonl RUN2.jsonl [RUN3.jsonl ...] '
         '[--out FILE.md] [--title "what was repeated"]')


def _load(path: str) -> dict[str, dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: r for r in rows}


def _option(argv: list[str], name: str) -> str | None:
    if name in argv:
        i = argv.index(name)
        if i + 1 >= len(argv):
            raise SystemExit(USAGE)
        value = argv[i + 1]
        del argv[i: i + 2]
        return value
    return None


def report(paths: list[str], runs: list[dict[str, dict]], title: str) -> list[str]:
    ids = [i for i in runs[0] if all(i in r for r in runs)]
    n = len(ids)
    scores = [sum(r[i]["correct"] for i in ids) for r in runs]
    md = [f"# Run-to-run variance: {title}", "", f"Items present in every run: {n}", ""]
    for k, (p, s) in enumerate(zip(paths, scores), 1):
        md.append(f"- run {k} (`{p}`): {fmt_rate(s, n)}")
    md += ["", f"Spread of the overall score: {min(scores)} to {max(scores)} of {n} ({max(scores) - min(scores)} items)"]
    same_output = [i for i in ids if len({r[i].get("got") for r in runs}) == 1]
    same_status = [i for i in ids if len({r[i]["correct"] for r in runs}) == 1]
    always_right = [i for i in ids if all(r[i]["correct"] for r in runs)]
    always_wrong = [i for i in ids if not any(r[i]["correct"] for r in runs)]
    md += [f"- same output (verdict or answered/refused) in every run: {len(same_output)}/{n}",
           f"- same correct/incorrect status in every run: {len(same_status)}/{n}",
           f"- always correct: {len(always_right)}, always wrong: {len(always_wrong)} {always_wrong}", ""]
    unstable = [i for i in ids if i not in same_status]
    md.append("Items whose correctness changed between runs:")
    md += [f"- {i}: " + ", ".join(f"run {k} {'OK' if r[i]['correct'] else 'MISS'} ({r[i].get('got')})"
                                  for k, r in enumerate(runs, 1)) for i in unstable] or ["- none"]
    output_only = [i for i in ids if i in same_status and i not in same_output]
    md += ["", "Items whose output changed but correctness did not:"]
    md += [f"- {i}: " + ", ".join(f"run {k} {r[i].get('got')}" for k, r in enumerate(runs, 1)) for i in output_only] or ["- none"]
    missing = sorted(set().union(*runs) - set(ids))
    if missing:
        md += ["", f"Not in every run (ignored): {missing}"]
    return md


def main(argv: list[str] | None = None) -> None:
    argv = list(argv if argv is not None else sys.argv[1:])
    out = _option(argv, "--out")
    title = _option(argv, "--title") or "repeated runs"
    if len(argv) < 2:
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)
    md = report(argv, [_load(p) for p in argv], title)
    if out:
        Path(out).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
