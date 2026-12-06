"""Check the search alone, with no model: does the right lesson come first for each task's topic, and is a topic with no lesson refused by the threshold?

    uv run --group llm --group agent python scripts/retrieval_check.py          the 20 golden tasks (a count, no tuning: it is a read-out)
    uv run --group llm --group agent python scripts/retrieval_check.py --dev    the 16 development tasks

A task that the whole assistant fails is a failure of the search, of the agent, or of both; this script says how much of it is the search. It searches with the topic
as written in the task, which is the best query the model could send.
"""

import sys

from ml_starter.lessongolden import DEV, GOLD
from ml_starter.lessons import THRESHOLD, Embedder, LessonStore


def main():
    items = DEV if "--dev" in sys.argv else GOLD
    store, embedder = LessonStore(read_only=True), Embedder()
    first = top3 = answerable = refused = traps = 0
    for topic, lesson_id in items:
        chunks = store.search(embedder.encode([topic])[0], k=12)
        ranked = list(dict.fromkeys(chunk["lesson_id"] for chunk in chunks))
        best = chunks[0]["score"]
        if lesson_id:
            answerable += 1
            first += ranked[0] == lesson_id
            top3 += lesson_id in ranked[:3]
            note = "first" if ranked[0] == lesson_id else f"rank {ranked.index(lesson_id) + 1}" if lesson_id in ranked else "not in the top 12 chunks"
        else:
            traps += 1
            refused += best < THRESHOLD
            note = "refused" if best < THRESHOLD else "NOT refused: the best chunk is over the threshold"
        print(f"{topic[:50]:50} best score {best:.3f} | {note}")
    print(f"right lesson first in {first} of {answerable} tasks, in the top three in {top3}; topics with no lesson refused by the threshold of {THRESHOLD}: {refused} of {traps}")


if __name__ == "__main__":
    main()
