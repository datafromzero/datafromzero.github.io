"""Trace one request to the answerer: one trace id for the request, one span for each step, tokens on the model's span, and a line in a log.

    uv run python scripts/trace_requests.py

The traces go to the same SQLite store as the runs of lesson MLE3 (mlflow.db), in an experiment of their own. The log has one line for each
request, in the style of lesson MLE14's request log, with the trace id in it, so that a line of the log and its trace can be joined.
"""

import json
import os
import time

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")  # one line of advice that MLflow logs on import

import mlflow  # noqa: E402

from ml_starter.answerer import Answerer  # noqa: E402
from ml_starter.requestlog import log_path  # noqa: E402
from ml_starter.train import TRACKING_URI  # noqa: E402

# Assumptions, not quotes: the dollars for a million tokens in and out, the prices of lesson MLE8.
PRICE_IN_PER_MILLION, PRICE_OUT_PER_MILLION = 1.00, 5.00
EXPERIMENT = "answerer-traces"
STEPS = ["retrieve", "prompt", "generate", "check"]


def open_traces(uri=TRACKING_URI):
    """Point MLflow at the store and the experiment that holds the traces."""
    mlflow.set_tracking_uri(uri)
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT)
    mlflow.set_experiment(EXPERIMENT)


class TracedAnswerer(Answerer):
    """The answerer with a span around each of its four steps and one around the whole request."""

    @mlflow.trace(name="retrieve", span_type="RETRIEVER")
    def retrieve(self, question):
        return super().retrieve(question)

    @mlflow.trace(name="prompt", span_type="CHAIN")
    def make_messages(self, question, found):
        return super().make_messages(question, found)

    @mlflow.trace(name="generate", span_type="LLM")
    def generate(self, messages, max_new_tokens=100):
        reply = super().generate(messages, max_new_tokens)
        mlflow.get_current_active_span().set_attributes({"prompt_tokens": int(reply["prompt_tokens"]), "completion_tokens": int(reply["completion_tokens"])})
        return reply

    @mlflow.trace(name="check", span_type="PARSER")
    def check(self, text, found):
        return super().check(text, found)

    @mlflow.trace(name="answer")
    def answer(self, question):
        return super().answer(question)


def cost_usd(prompt_tokens, completion_tokens):
    """The dollars of one request at the assumed prices."""
    return (prompt_tokens * PRICE_IN_PER_MILLION + completion_tokens * PRICE_OUT_PER_MILLION) / 1_000_000


def trace_request(answerer, request_id, question):
    """Answer one question inside one trace, append a line to the log, and return that line."""
    started = time.perf_counter()
    result = answerer.answer(question)
    seconds = time.perf_counter() - started
    trace_id = mlflow.get_last_active_trace_id()
    row = {
        "request_id": request_id,
        "trace_id": trace_id,
        "answered": result["answer"] is not None,
        "prompt_tokens": int(result["prompt_tokens"]),
        "completion_tokens": int(result["completion_tokens"]),
        "latency_ms": round(seconds * 1000, 1),
        "cost_usd": cost_usd(result["prompt_tokens"], result["completion_tokens"]),
    }
    path = log_path().with_name("llm_requests.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:
        file.write(json.dumps(row) + "\n")
    return row


def span_milliseconds(trace_id):
    """The milliseconds of each step of one trace, from the trace in the store: {step: ms}."""
    mlflow.flush_trace_async_logging()  # traces are written in the background; wait until this one is in the store
    spans = mlflow.get_trace(trace_id).data.spans
    return {span.name: (span.end_time_ns - span.start_time_ns) / 1e6 for span in spans if span.name in STEPS}
