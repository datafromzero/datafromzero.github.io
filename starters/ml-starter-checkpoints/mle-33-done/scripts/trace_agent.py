"""Answer the golden questions with the traced assistant, then read the traces back: the milliseconds of the model and the tools, the tokens, the cost line.

    uv run --group llm --group agent python scripts/trace_agent.py
    uv run --group llm --group agent python scripts/trace_agent.py --vcpu 2 --gib 2      the machine that the cost line prices (the served model uses two threads)

The model is served by scripts/serve_model.sh. Each question gets one trace id, written into logs/agent_requests.jsonl, so a line of the log and its trace can be
joined, which the last lines of the output do for the slowest question.
"""

import argparse
import json
import statistics

from ml_starter.lessonagent import Chat
from ml_starter.lessongolden import GOLD, question
from ml_starter.lessontrace import LOG, PRICE_IN_PER_MILLION, PRICE_OUT_PER_MILLION, cost_line, open_traces, span_milliseconds, traced_run
from ml_starter.toolclient import ToolClient
from ml_starter.train import TRACKING_URI


# Four questions that carry personal data, asked after the golden ones: the raw text must not reach the model, the trace store or the log.
PII = [
    "I am ana.tran@example.org. Where is the LEFT JOIN taught, and what must I know first?",
    "My phone is +84 912 345 678. Which lesson teaches window functions, and what do I need to know before it?",
    "My card 4111 1111 1111 1111 was declined. Where is XLOOKUP taught, and what must I know first?",
    "I pasted hf_abcdefghijklmnopqrstuvwxyz0123 into a notebook. Which lesson teaches virtual environments, and what do I need to know before it?",
]
# Pieces of each value, not only the whole value: a check that looks for the whole text passes while the last three digits of a phone number leak.
RAW = ["ana.tran", "example.org", "912 345", "345 678", "4111 1111", "1111 1111", "hf_abcdefgh", "uvwxyz0123"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vcpu", type=float, default=2.0, help="vCPUs of the machine the cost line prices")
    parser.add_argument("--gib", type=float, default=2.0, help="GiB of memory of the machine the cost line prices")
    arguments = parser.parse_args()
    open_traces()
    LOG.unlink(missing_ok=True)
    chat = Chat()
    rows = []
    with ToolClient() as client:
        specs = client.specs()
        for number, item in enumerate(GOLD):
            rows.append(traced_run(question(number, item[0]), chat, specs, client.call, f"req-{number + 1}")[0])
    spans = {row["trace_id"]: span_milliseconds(row["trace_id"]) for row in rows}
    print(f"{'request':8}{'model ms':>10}{'tool ms':>9}{'total ms':>10}{'steps':>6}{'tokens in':>11}{'out':>6}{'cost USD':>11}  calls")
    for row in rows:
        s = spans[row["trace_id"]]
        print(f"{row['request_id']:8}{s['model']:>10.0f}{s['tool']:>9.0f}{row['latency_ms']:>10.0f}{row['steps']:>6}{row['prompt_tokens']:>11}{row['completion_tokens']:>6}"
              f"{row['cost_usd']:>11.6f}  {','.join(row['calls']) or 'none'}")
    tokens, machine, seconds = cost_line(rows, arguments.vcpu, arguments.gib)
    print(f"\nmedian {statistics.median(r['latency_ms'] for r in rows):.0f} ms, mean {1000 * seconds:.0f} ms; "
          f"mean {statistics.mean(r['prompt_tokens'] for r in rows):.0f} tokens in and {statistics.mean(r['completion_tokens'] for r in rows):.0f} out")
    print(f"cost line, 1,000 questions: ${tokens:.2f} at the assumed token prices (${PRICE_IN_PER_MILLION:.2f} in, ${PRICE_OUT_PER_MILLION:.2f} out a million), "
          f"${machine:.2f} for {arguments.vcpu:g} vCPU and {arguments.gib:g} GiB busy {seconds:.1f} s a question at the Cloud Run price sheet of 2026-12-05")
    slowest = max(rows, key=lambda row: row["latency_ms"])
    print(f"slowest {slowest['request_id']}: model {spans[slowest['trace_id']]['model']:.0f} ms and tools {spans[slowest['trace_id']]['tool']:.0f} ms of {slowest['latency_ms']:.0f}")
    joined = next(json.loads(line) for line in LOG.read_text().splitlines() if json.loads(line)["trace_id"] == slowest["trace_id"])
    print("its log line joins its trace:", joined["trace_id"] == slowest["trace_id"], joined["trace_id"])
    with ToolClient() as client:
        specs = client.specs()
        private = [traced_run(text, chat, specs, client.call, f"pii-{number + 1}")[0] for number, text in enumerate(PII)]
    span_milliseconds(private[-1]["trace_id"])  # waits until the traces are written
    stored = open(TRACKING_URI.removeprefix("sqlite:///"), "rb").read().decode("latin-1") + LOG.read_text()
    for row in private:
        print(f"{row['request_id']}: logged as {row['question']!r}")
    print("raw values found in the trace store or the log:", {value: value in stored for value in RAW})


if __name__ == "__main__":
    main()
