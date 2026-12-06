"""Count how many of the first 1,000 logged requests a canary would send to the candidate, for three shares.

    uv run python scripts/replay.py            once, to write logs/replay.jsonl
    uv run python scripts/canary_count.py

The count is exact because the route is a function of the request id: ask again and the same ids go to the candidate.
"""

import json

from ml_starter.rollout import route

IDS = [json.loads(line)["request_id"] for line in open("logs/replay.jsonl")][:1000]


def main():
    print(f"{len(IDS)} logged request ids, from {IDS[0]} to {IDS[-1]}")
    for share in (5, 10, 50):
        chosen = [i for i in IDS if route(i, share) == "candidate"]
        print(f"share {share:>2}%: {len(chosen)} requests go to the candidate, the first ids are {chosen[:5]}")
    first = [i for i in IDS if route(i, 10) == "candidate"]
    second = [i for i in IDS if route(i, 10) == "candidate"]
    print("the 10% set is the same on a second ask:", first == second)
    five, fifty = {i for i in IDS if route(i, 5) == "candidate"}, {i for i in IDS if route(i, 50) == "candidate"}
    print(f"every request of the 5% share is also in the 50% share: {five <= fifty}")


if __name__ == "__main__":
    main()
