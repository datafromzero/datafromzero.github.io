"""One request gets one trace, the trace id is in the log line, and the cost of a request is its tokens times the assumed prices.

The model is not loaded here: a stub answers, so these tests run without the `llm` group.
"""

import json

import mlflow
import pytest

from ml_starter import tracing


class Stub(tracing.TracedAnswerer):
    """The traced answerer with its models left out: `answer` returns a fixed result, and records its span like the real one."""

    def __init__(self):
        pass

    @mlflow.trace(name="answer")
    def answer(self, question):
        return {"answer": "an answer", "prompt_tokens": 1000, "completion_tokens": 100}


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("REQUEST_LOG", str(tmp_path / "requests.jsonl"))
    tracing.open_traces(f"sqlite:///{tmp_path / 'store.db'}")


def test_the_cost_is_tokens_in_and_out_at_the_assumed_prices():
    assert tracing.cost_usd(1_000_000, 0) == tracing.PRICE_IN_PER_MILLION
    assert tracing.cost_usd(0, 1_000_000) == tracing.PRICE_OUT_PER_MILLION
    assert tracing.cost_usd(1000, 100) == pytest.approx(0.0015)


def test_a_request_leaves_a_log_line_that_names_its_trace(store, tmp_path):
    row = tracing.trace_request(Stub(), "req-1", "a question")
    lines = [json.loads(line) for line in (tmp_path / "llm_requests.jsonl").read_text().splitlines()]
    assert lines == [row]
    assert row["trace_id"] and row["answered"] and row["cost_usd"] == pytest.approx(0.0015)
    mlflow.flush_trace_async_logging()
    assert mlflow.get_trace(row["trace_id"]).info.trace_id == row["trace_id"]
