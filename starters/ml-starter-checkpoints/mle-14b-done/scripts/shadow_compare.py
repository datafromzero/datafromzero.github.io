"""Shadow the candidate prompt: answer logged questions with both aliases, show nobody the candidate's answers, and compare the two offline.

    uv run --group llm python scripts/shadow_compare.py

The sixteen development questions play the part of logged requests (this starter has no log of real questions). The two numbers printed for each alias
are the ones the trigger of docs/rollout_plan.md reads: the share of answered requests and the median latency.
"""

import statistics

from ml_starter import prompts
from ml_starter.answerer import Answerer
from ml_starter.golden import DEV
from ml_starter.rollout import shadow


def answered(result):
    """A request counts as answered when the reply was valid and not a refusal."""
    return result["valid"] and result["answer"] is not None


def main():
    versions = {alias: prompts.load(alias)[0] for alias in ("champion", "candidate")}
    both = shadow(Answerer(), [item[0] for item in DEV])
    for alias in ("champion", "candidate"):
        results = [row[alias] for row in both]
        rate = sum(answered(result) for result in results) / len(results)
        median = statistics.median(result["latency_ms"] for result in results)
        print(f"@{alias} (version {versions[alias]}): answered {rate:.0%} of {len(results)} requests, median latency {median:.0f} ms")
    differ = sum(row["champion"]["answer"] != row["candidate"]["answer"] for row in both)
    print(f"the two aliases gave a different answer to {differ} of {len(both)} questions")


if __name__ == "__main__":
    main()
