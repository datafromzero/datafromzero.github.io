"""Compare two systems on the same tasks: the tasks each passes, and the paired difference with a 95 percent interval from resamples of the tasks.

    uv run python scripts/compare_systems.py runs/agent.json runs/baseline.json

Each file is written by `scripts/agent_gate.py --save`. The difference is the first system minus the second, in tasks; both sides are scored on the same resamples of
the same tasks (the paired bootstrap of lesson MLE9). With 20 tasks the interval is wide on purpose: read it before you read the difference.
"""

import json
import sys

from ml_starter.lessongolden import paired_interval


def main():
    first, second = (json.load(open(path)) for path in sys.argv[1:3])
    a, b = [row["pass"] for row in first], [row["pass"] for row in second]
    assert [row["topic"] for row in first] == [row["topic"] for row in second], "the two files are not the same tasks"
    both, only_a, only_b = sum(x and y for x, y in zip(a, b)), sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b))
    difference, low, high = paired_interval(a, b)
    print(f"{sys.argv[1]}: {sum(a)} of {len(a)} pass | {sys.argv[2]}: {sum(b)} of {len(b)} pass | both {both}, only the first {only_a}, only the second {only_b}")
    print(f"difference {difference:+.1f} tasks, 95% interval {low:+.1f} to {high:+.1f} ({len(a)} tasks, 2,000 resamples, seed 2026)")


if __name__ == "__main__":
    main()
