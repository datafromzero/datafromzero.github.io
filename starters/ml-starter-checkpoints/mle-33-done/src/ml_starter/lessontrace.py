"""Trace one run of the lesson assistant: one trace for the question, one span for each model call and each tool call, tokens on the model spans, a line in a log.

    uv run --group llm --group agent python scripts/trace_agent.py

The traces go to the same SQLite store as the runs of lesson MLE3 (mlflow.db), in an experiment of their own, as in lesson MLE14. The log has one line for each
question, with the trace id in it, so that a line of the log and its trace can be joined. Two prices make the cost line: the tokens at the assumed prices of lesson
MLE8, and the seconds of the machine at the price sheet of lesson MLE31.
"""

import json
import os
import time

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")  # one line of advice that MLflow logs on import

import mlflow  # noqa: E402

from ml_starter.config import ROOT  # noqa: E402
from ml_starter.lessonagent import EXAMPLES, PROMPT, run_agent  # noqa: E402
from ml_starter.redact import redact  # noqa: E402
from ml_starter.tracing import PRICE_IN_PER_MILLION, PRICE_OUT_PER_MILLION, cost_usd  # noqa: E402,F401
from ml_starter.train import TRACKING_URI  # noqa: E402

EXPERIMENT = "lesson-assistant-traces"
LOG = ROOT / "logs" / "agent_requests.jsonl"
# Assumptions, not quotes of a contract: the default prices of Cloud Run (active time, request-based billing, Iowa) read on 2026-12-05, as in lesson MLE31.
DOLLARS_PER_VCPU_SECOND = 0.000024
DOLLARS_PER_GIB_SECOND = 0.0000025
DOLLARS_PER_MILLION_REQUESTS = 0.40


def open_traces(uri=TRACKING_URI):
    """Point MLflow at the store and the experiment that holds the traces."""
    mlflow.set_tracking_uri(uri)
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT)
    mlflow.set_experiment(EXPERIMENT)


def machine_dollars(seconds, vcpu, gib):
    """The dollars of one request that keeps a machine of `vcpu` and `gib` busy for `seconds` (the request charge is added by the caller)."""
    return seconds * (DOLLARS_PER_VCPU_SECOND * vcpu + DOLLARS_PER_GIB_SECOND * gib)


def traced_run(task, chat, specs, act, request_id, system=PROMPT, examples=EXAMPLES):
    """Run the agent on one question inside one trace; append a line to the log and return it with the state. The question is redacted first, so that the model,
    the trace and the log only ever hold the redacted text."""
    task = redact(task)

    @mlflow.trace(name="model", span_type="LLM")
    def model(messages, tools=None):
        reply = chat(messages, tools=tools)
        mlflow.get_current_active_span().set_attributes({"prompt_tokens": int(reply["prompt_tokens"]), "completion_tokens": int(reply["completion_tokens"])})
        return reply

    @mlflow.trace(name="tool", span_type="TOOL")
    def tool(name, arguments):
        mlflow.get_current_active_span().set_attributes({"tool": name})
        return act(name, arguments)

    @mlflow.trace(name="ask")
    def ask():
        return run_agent(task, model, specs, tool, system=system, examples=examples)

    started = time.perf_counter()
    state = ask()
    seconds = time.perf_counter() - started
    row = {
        "request_id": request_id,
        "question": task,
        "trace_id": mlflow.get_last_active_trace_id(),
        "steps": state["steps"],
        "calls": [name for name, _ in state["calls"]],
        "stopped": state["stopped"],
        "prompt_tokens": state["tokens_in"],
        "completion_tokens": state["tokens_out"],
        "latency_ms": round(seconds * 1000, 1),
        "cost_usd": cost_usd(state["tokens_in"], state["tokens_out"]),
    }
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as file:
        file.write(json.dumps(row) + "\n")
    return row, state


def span_milliseconds(trace_id):
    """The milliseconds of each kind of span of one trace, from the trace in the store: {"model": ms, "tool": ms}, summed over the spans of that kind."""
    mlflow.flush_trace_async_logging()  # traces are written in the background; wait until this one is in the store
    totals = {"model": 0.0, "tool": 0.0}
    for span in mlflow.get_trace(trace_id).data.spans:
        if span.name in totals:
            totals[span.name] += (span.end_time_ns - span.start_time_ns) / 1e6
    return totals


def cost_line(rows, vcpu, gib):
    """The cost of 1,000 questions, two ways, from the log lines of a run: (dollars of the tokens at the assumed prices, dollars of the machine's busy seconds
    at the price sheet, mean seconds of a question)."""
    count = len(rows)
    tokens = 1000 * sum(row["cost_usd"] for row in rows) / count
    seconds = sum(row["latency_ms"] for row in rows) / count / 1000
    machine = 1000 * machine_dollars(seconds, vcpu, gib) + 1000 * DOLLARS_PER_MILLION_REQUESTS / 1_000_000
    return tokens, machine, seconds
