from uniagent.compare_runs import compare
from uniagent.stats import mcnemar_exact, wilson


def test_wilson_known_values():
    lo, hi = wilson(8, 10)
    assert abs(lo - 0.49) < 0.01 and abs(hi - 0.94) < 0.01
    lo, hi = wilson(40, 40)
    assert abs(lo - 0.91) < 0.01 and hi == 1.0
    assert wilson(0, 0) == (0.0, 1.0)


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(5, 5) == 1.0
    assert abs(mcnemar_exact(0, 6) - 0.03125) < 1e-9


def test_compare_lists_fixed_and_broken():
    base = {"a": {"correct": True}, "b": {"correct": False}, "c": {"correct": True}}
    cand = {"a": {"correct": True}, "b": {"correct": True}, "c": {"correct": False}}
    text = "\n".join(compare(base, cand))
    assert "fixed by candidate: 1 ['b']" in text and "broken by candidate: 1 ['c']" in text
