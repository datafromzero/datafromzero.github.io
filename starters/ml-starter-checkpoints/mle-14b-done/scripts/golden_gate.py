"""The gate for a prompt: answer the golden questions with the text in a file and fail when fewer than FLOOR of them pass all three checks.

    uv run --group llm python scripts/golden_gate.py prompts/answerer.txt
    uv run --group llm python scripts/golden_gate.py prompts/answerer.txt --dev     the development questions, to set the floor

The exit code is 0 when the count reaches the floor and 1 when it does not, which is all a CI job needs.
"""

import argparse
import sys
from pathlib import Path

from ml_starter.answerer import Answerer
from ml_starter.golden import DEV, GOLD, passes

# The floor is set once, on the 16 development questions, with the prompt that is live, and written here with the date and the count it came from.
# The golden questions then only say yes or no. A floor that is moved to let a change through is no longer a floor.
FLOOR = 3  # 2026-12-05: the live prompt (version 1) passed 3 of the 16 development questions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt_file")
    parser.add_argument("--dev", action="store_true", help="use the development questions and do not apply the floor")
    arguments = parser.parse_args()
    items = DEV if arguments.dev else GOLD
    answerer = Answerer(prompt=Path(arguments.prompt_file).read_text().strip())
    ok, results = passes(answerer, items)
    for item, passed in zip(items, ok):
        print(("pass  " if passed else "FAIL  ") + item[0])
    count = sum(ok)
    if arguments.dev:
        print(f"{count} of {len(items)} development questions pass")
        return 0
    print(f"{count} of {len(items)} golden questions pass; the floor is {FLOOR}")
    return 0 if count >= FLOOR else 1


if __name__ == "__main__":
    sys.exit(main())
