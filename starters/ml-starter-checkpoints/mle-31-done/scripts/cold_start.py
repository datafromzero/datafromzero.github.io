"""Time a cold start: from `docker run` to the first 200 answer of /health, and to the first scored person, with the image already on the machine.

    uv run python scripts/cold_start.py                           five starts of the image churn-slim
    uv run python scripts/cold_start.py --cpus 0.5 --memory 512m  the same, with the limits of compose.yml

Every start is a new container, so nothing is warm but the image and the operating system's file cache.
"""

import argparse
import statistics
import subprocess
import sys
import time
import urllib.request

from ml_starter.config import ROOT

IMAGE, PORT, TOKEN, STARTS = "churn-slim", 8765, "cold-start-test", 5
URL = f"http://127.0.0.1:{PORT}"


def get(path, request=None):
    """The status of one request, or None when nothing answers yet."""
    try:
        with urllib.request.urlopen(request or URL + path, timeout=1) as reply:
            return reply.status
    except OSError:
        return None


def one_start(limits):
    """Seconds from the start of `docker run` to the first /health 200 and to the first answer from /predict."""
    started = time.perf_counter()
    name = subprocess.run(["docker", "run", "-d", "--rm", *limits, "-p", f"{PORT}:8000", "-e", f"API_TOKEN={TOKEN}", IMAGE], check=True, capture_output=True, text=True).stdout.strip()
    try:
        while get("/health") != 200:
            time.sleep(0.02)
        healthy = time.perf_counter() - started
        person = (ROOT / "scripts" / "person.json").read_bytes()
        request = urllib.request.Request(URL + "/predict", data=person, headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
        while get("", request) != 200:
            time.sleep(0.02)
        return healthy, time.perf_counter() - started
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cpus")
    parser.add_argument("--memory")
    arguments = parser.parse_args()
    limits = (["--cpus", arguments.cpus] if arguments.cpus else []) + (["--memory", arguments.memory] if arguments.memory else [])
    rows = [one_start(limits) for _ in range(STARTS)]
    for number, (healthy, scored) in enumerate(rows, start=1):
        print(f"start {number}: /health 200 after {healthy:.2f} s, first score after {scored:.2f} s")
    print(f"median: /health {statistics.median(row[0] for row in rows):.2f} s, first score {statistics.median(row[1] for row in rows):.2f} s")


if __name__ == "__main__":
    sys.exit(main())
