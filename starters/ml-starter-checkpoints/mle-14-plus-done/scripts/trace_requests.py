"""Answer five requests with the traced answerer, then read the traces back: the milliseconds of each step, the tokens, the cost, the median.

    uv run --group llm python scripts/trace_requests.py

Each request gets one trace id. The id is written into logs/llm_requests.jsonl, so a line of the log and its trace can be joined, which the
last lines of the output do for the slowest request.
"""

import json
import statistics

from ml_starter.golden import DEV
from ml_starter.requestlog import log_path
from ml_starter.tracing import STEPS, TracedAnswerer, open_traces, span_milliseconds, trace_request

# Four questions the corpus answers and one it does not, so that one request stops after the first step.
QUESTIONS = [item[0] for item in DEV[:4]] + ["How tall is Mount Everest?"]


def main():
    open_traces()
    answerer = TracedAnswerer()
    log = log_path().with_name("llm_requests.jsonl")
    log.unlink(missing_ok=True)
    rows = [trace_request(answerer, f"req-{number}", question) for number, question in enumerate(QUESTIONS, start=1)]
    spans = {row["trace_id"]: span_milliseconds(row["trace_id"]) for row in rows}

    print(f"{'request':8}" + "".join(f"{step:>10}" for step in STEPS) + f"{'total ms':>10}{'tokens in':>11}{'out':>6}{'cost USD':>12}")
    for row in rows:
        steps = spans[row["trace_id"]]
        print(f"{row['request_id']:8}" + "".join(f"{steps[step]:>10.0f}" if step in steps else f"{'-':>10}" for step in STEPS)
              + f"{row['latency_ms']:>10.0f}{row['prompt_tokens']:>11}{row['completion_tokens']:>6}{row['cost_usd']:>12.6f}")

    print(f"\nmedian latency {statistics.median(row['latency_ms'] for row in rows):.0f} ms, total cost {sum(row['cost_usd'] for row in rows):.6f} USD")
    slowest = max(rows, key=lambda row: row["latency_ms"])
    step, milliseconds = max(spans[slowest["trace_id"]].items(), key=lambda pair: pair[1])
    print(f"slowest request {slowest['request_id']}: its slowest step is {step} ({milliseconds:.0f} ms of {slowest['latency_ms']:.0f})")

    lines = [json.loads(line) for line in log.read_text().splitlines()]
    joined = next(line for line in lines if line["trace_id"] == slowest["trace_id"])
    print(f"log line {joined['request_id']} carries trace_id {joined['trace_id']}; the store holds {len(spans[joined['trace_id']])} step spans for it")


if __name__ == "__main__":
    main()
