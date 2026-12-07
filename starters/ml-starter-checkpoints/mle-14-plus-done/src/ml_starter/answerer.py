"""The retrieval answerer of lessons MLE9 and MLE10 as four steps, run by the small model: retrieve, prompt, generate, check.

    uv sync --group llm
    uv run python -m ml_starter.answerer "What does PARTITION BY do inside OVER?"

The corpus is eight published lessons of the SQL stage (CC BY 4.0), read from the release tag v1.0.0 and kept in corpus/. The models are
`sentence-transformers/all-MiniLM-L6-v2` (Apache 2.0) and `ibm-granite/granite-4.0-350m` (made by IBM, Apache 2.0), at the revisions below, on the CPU.
"""

import re
import sys
import time
import urllib.request

import numpy as np
from pydantic import BaseModel, ValidationError

from ml_starter.config import ROOT

TEXT_BASE = "https://raw.githubusercontent.com/datafromzero/datafromzero.github.io/v1.0.0/src/content/docs/sql/"
LESSONS = ["null-handling", "group-by-having", "inner-join", "left-join-anti-join", "window-functions", "ctes", "dates-and-time", "case-expressions"]
SKIP_SECTIONS = {"Warm-up", "Finish it", "On your own", "Check yourself"}  # recall prompts and exercises are not teaching text
EMB_NAME, EMB_REVISION = "sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
LLM_NAME, LLM_REVISION = "ibm-granite/granite-4.0-350m", "bd8a1497065c0d6ba1ef19af6b0d2b14bacf71c2"
CHUNK_WORDS = 120  # chunks of whole paragraphs, at most this many words
THRESHOLD = 0.40  # the cosine below which the system refuses without calling the model
# The instruction of the first version. Lesson MLE14b keeps the live one in a registry; this text is only the first thing put there.
PROMPT_V1 = ("Answer the question using only the numbered sources. Reply with JSON only, like {\"answer\": \"one or two sentences\", \"sources\": [1]}, "
             "where sources lists the numbers of the sources you used. If the sources do not contain the answer, reply {\"answer\": null, \"sources\": []}.")


def read_lesson(slug):
    """The raw text of one lesson: the copy in corpus/, or downloaded from the tag and kept there."""
    path = ROOT / "corpus" / f"{slug}.mdx"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(TEXT_BASE + slug + ".mdx", timeout=30) as reply:
            path.write_bytes(reply.read())
    return path.read_text(encoding="utf-8")


def paragraphs(raw):
    """The prose paragraphs of a lesson as (section heading, text): no front matter, figures, code, tables or exercise sections."""
    raw = re.sub(r"\A---\n.*?\n---\n", "", raw, flags=re.S)
    raw = re.sub(r"<figure.*?</figure>|<svg.*?</svg>|<RunSQL.*?/>|```.*?```", "", raw, flags=re.S)
    found, section = [], ""
    for block in re.split(r"\n\s*\n", raw):
        block = block.strip()
        if block.startswith("#"):
            section = block.lstrip("#").strip()
        elif block and section not in SKIP_SECTIONS and not block.startswith(("<", "|", "{/*")):
            block = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", re.sub(r"<[^>]+>", "", block)).replace("*", "").replace("`", "")
            block = re.sub(r"\s+", " ", block).strip()
            if len(block.split()) >= 8:  # a few words are a label, not a paragraph
                found.append((section, block))
    return found


def make_chunks(corpus, target_words=CHUNK_WORDS):
    """Chunks of whole paragraphs, each (lesson, section, text), at most `target_words` words unless one paragraph is longer."""
    chunks = []
    for slug, items in corpus.items():
        current, count, head = [], 0, ""
        for section, text in items:
            size = len(text.split())
            if current and count + size > target_words:
                chunks.append((slug, head, " ".join(current)))
                current, count = [], 0
            if not current:
                head = section
            current.append(text)
            count += size
        if current:
            chunks.append((slug, head, " ".join(current)))
    return chunks


class Cited(BaseModel):
    answer: str | None
    sources: list[int]


class Answerer:
    """Corpus, embedding model and language model in one object, with the four steps as methods."""

    def __init__(self, prompt=PROMPT_V1, threshold=THRESHOLD, k=3):
        import torch
        from sentence_transformers import SentenceTransformer
        from transformers import AutoModelForCausalLM, AutoTokenizer

        torch.set_num_threads(2)  # two threads in every run, so that the timings are measured the same way
        self.torch, self.prompt, self.threshold, self.k = torch, prompt, threshold, k
        self.chunks = make_chunks({slug: paragraphs(read_lesson(slug)) for slug in LESSONS})
        self.embedder = SentenceTransformer(EMB_NAME, revision=EMB_REVISION, device="cpu")
        self.vectors = self.embedder.encode([chunk[2] for chunk in self.chunks])
        self.tokenizer = AutoTokenizer.from_pretrained(LLM_NAME, revision=LLM_REVISION)
        self.model = AutoModelForCausalLM.from_pretrained(LLM_NAME, revision=LLM_REVISION, dtype=torch.float32).eval()

    def retrieve(self, question):
        """The k chunks most similar to the question, as (cosine, number of the chunk)."""
        scores = self.vectors @ self.embedder.encode([question])[0]
        return [(round(float(scores[i]), 3), int(i)) for i in np.argsort(-scores)[: self.k]]

    def make_messages(self, question, found):
        """The request to the model: the instruction, the numbered sources and the question."""
        sources = "\n".join(f"[{n}] {self.chunks[i][2]}" for n, (score, i) in enumerate(found, start=1))
        return [{"role": "system", "content": self.prompt}, {"role": "user", "content": f"Sources:\n{sources}\n\nQuestion: {question}"}]

    def generate(self, messages, max_new_tokens=100):
        """One greedy request: the text, the prompt tokens and the completion tokens (end marker not counted)."""
        ids = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True)["input_ids"]
        with self.torch.no_grad():
            out = self.model.generate(input_ids=ids, attention_mask=self.torch.ones_like(ids), max_new_tokens=max_new_tokens, do_sample=False)
        written = out[0][ids.shape[1]:].tolist()
        return {"text": self.tokenizer.decode(written, skip_special_tokens=True), "prompt_tokens": ids.shape[1],
                "completion_tokens": sum(1 for token in written if token != self.tokenizer.eos_token_id)}

    def check(self, text, found):
        """The reply as a validated object, and whether every source it cites is one that was given."""
        try:
            parsed = Cited.model_validate_json(text)
        except ValidationError:
            return {"answer": None, "sources": [], "valid": False}
        return {"answer": parsed.answer, "sources": parsed.sources, "valid": all(1 <= n <= len(found) for n in parsed.sources)}

    def answer(self, question):
        """The whole system: retrieve, refuse when nothing is close, otherwise prompt, generate and check."""
        found = self.retrieve(question)
        if found[0][0] < self.threshold:
            return {"found": found, "answer": None, "sources": [], "valid": True, "abstained": True, "prompt_tokens": 0, "completion_tokens": 0}
        reply = self.generate(self.make_messages(question, found))
        return {**reply, **self.check(reply["text"], found), "found": found, "abstained": False}


def main():
    answerer = Answerer()
    started = time.perf_counter()
    result = answerer.answer(sys.argv[1] if len(sys.argv) > 1 else "What does PARTITION BY do inside OVER?")
    print(f"{result['answer']!r} cites {result['sources']}; {result['prompt_tokens']} prompt and {result['completion_tokens']} completion tokens, {time.perf_counter() - started:.1f} s")


if __name__ == "__main__":
    main()
