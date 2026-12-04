"""Evaluation set files (eval/*.jsonl) and the labelled items the offline retrieval experiments use."""

from __future__ import annotations

import json
from pathlib import Path

EVAL = Path(__file__).resolve().parents[2] / "eval"

DEV = ["questions", "hard_questions", "claims", "scenarios"]
HELDOUT = ["heldout_claims", "heldout_scenarios", "heldout_questions"]
FRESH = ["fresh_claims", "fresh_scenarios", "fresh_questions"]


def load(name: str) -> list[dict]:
    return [json.loads(x) for x in (EVAL / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def item_text(row: dict) -> str:
    for key in ("claim", "situation", "question"):
        if key in row:
            return row[key]
    raise KeyError(f"item {row.get('id')} has no claim, situation or question")


def gold_items(names: list[str]) -> list[dict]:
    """Items with at least one gold article (unanswerable questions and not_addressed claims have none)."""
    return [{"set": name, "id": r["id"], "text": item_text(r), "gold": r["gold"]}
            for name in names for r in load(f"{name}.jsonl") if r.get("gold") and r.get("answerable", True)]
