"""The baseline of the capstone: the retrieval answerer of lesson MLE9 over the lesson store, with no tools and no loop.

Retrieve the three best published chunks, refuse when the best is under the threshold, put the chunks in a prompt (each headed by its lesson id and title, the
facts a chunk carries) and make one call to the served model. The instruction is the one of lesson MLE9. No chunk holds a lesson's prerequisites: they live
in the front matter, which this system never reads.
"""

import re

from pydantic import ValidationError

from ml_starter.answerer import PROMPT_V1, Cited
from ml_starter.lessons import THRESHOLD

REFUSED = "no lesson teaches this topic"


class LessonRag:
    def __init__(self, store, embedder, chat):
        self.store, self.embedder, self.chat = store, embedder, chat

    def answer(self, question):
        """The whole baseline for one question: the answer text, the lessons of the sources it cites, tokens and seconds."""
        found = self.store.search(self.embedder.encode([question])[0], k=3)
        if not found or found[0]["score"] < THRESHOLD:
            return {"answer": REFUSED, "cited": [], "prompt_tokens": 0, "completion_tokens": 0, "seconds": 0.0}
        sources = "\n".join(f"[{n}] (lesson {c['lesson_id']}: {c['title']}) {c['text']}" for n, c in enumerate(found, start=1))
        reply = self.chat([{"role": "system", "content": PROMPT_V1}, {"role": "user", "content": f"Sources:\n{sources}\n\nQuestion: {question}"}])
        try:
            parsed = Cited.model_validate_json(reply["text"])
            text, cited = (parsed.answer if parsed.answer is not None else REFUSED), [found[n - 1]["lesson_id"] for n in parsed.sources if 1 <= n <= len(found)]
        except ValidationError:
            text, cited = re.sub(r"\s+", " ", reply["text"]).strip(), []  # a reply that is not valid JSON is scored as written
        return {"answer": text, "cited": cited, "prompt_tokens": reply["prompt_tokens"], "completion_tokens": reply["completion_tokens"], "seconds": reply["seconds"]}
