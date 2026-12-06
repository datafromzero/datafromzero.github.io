"""Roll out a candidate prompt safely: route a fixed share of requests to it by a hash of the request id, and answer logged questions with it in the shadow.

    from ml_starter.rollout import route, PromptService

`route` is a pure function of the request id, so the same ids go to the candidate every time, on any machine. `PromptService` reads the aliases of
the prompt registry on every request, so moving an alias changes the next answer with no restart and no deploy.
"""

import hashlib
import time

from ml_starter import prompts


def bucket(request_id):
    """A number from 0 to 99 that depends only on the request id."""
    return int(hashlib.sha256(str(request_id).encode()).hexdigest(), 16) % 100


def route(request_id, share):
    """'candidate' for the requests whose bucket is under the share (in percent), 'champion' for the rest."""
    return "candidate" if bucket(request_id) < share else "champion"


class PromptService:
    """Answers with the prompt version an alias names at the moment of the request."""

    def __init__(self, answerer, share=0):
        self.answerer, self.share = answerer, share

    def ask(self, request_id, question):
        """One answer, and which alias and which prompt version produced it."""
        alias = route(request_id, self.share)
        version, text = prompts.load(alias)
        self.answerer.prompt = text
        return {**self.answerer.answer(question), "alias": alias, "prompt_version": version}


def shadow(answerer, questions):
    """Answer each logged question with the champion and with the candidate, and return both results. Nobody is shown the candidate's."""
    both = []
    for question in questions:
        row = {}
        for alias in ("champion", "candidate"):
            answerer.prompt = prompts.load(alias)[1]
            started = time.perf_counter()
            row[alias] = {**answerer.answer(question), "latency_ms": (time.perf_counter() - started) * 1000}
        both.append(row)
    return both
