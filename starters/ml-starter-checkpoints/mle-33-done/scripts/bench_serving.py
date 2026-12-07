"""Time the served model on the prompts the agent really sends: time to first token, seconds for the whole reply, and tokens a second, one request at a time and then four at once.

    uv run --group llm --group agent python scripts/bench_serving.py

The prompts are the first step of each golden question (the instruction, the two worked exchanges, the three tool descriptions and the question: the longest prompt
the agent sends) and the second step of the same questions when the first step called a tool. The first request is a warm-up and is dropped. Streaming is
how a first token can be timed: the server sends each token as it is written.
"""

import json
import statistics
import threading
import time
import urllib.request

from ml_starter.lessonagent import END_MARK, EXAMPLES, LLM_URL, PROMPT, Chat
from ml_starter.lessongolden import GOLD, question
from ml_starter.toolclient import ToolClient


def one_request(prompt, max_new_tokens=120):
    """Stream one completion; return (seconds to the first token, seconds in all, tokens written)."""
    body = json.dumps({"prompt": prompt, "max_tokens": max_new_tokens, "temperature": 0, "stop": [END_MARK], "stream": True}).encode()
    request = urllib.request.Request(f"{LLM_URL}/v1/completions", data=body, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    first, tokens = None, 0
    with urllib.request.urlopen(request, timeout=300) as reply:
        for line in reply:
            line = line.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            if json.loads(line[6:])["choices"][0]["text"]:
                tokens += 1
                if first is None:
                    first = time.perf_counter() - started
    return first, time.perf_counter() - started, tokens


def percentile(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, round(q * (len(values) - 1)))]


def summary(label, rows):
    first, total, tokens = zip(*rows)
    rate = [(n - 1) / (t - f) for f, t, n in rows if n > 1 and t > f]
    print(f"{label}: {len(rows)} requests | time to first token p50 {1000 * statistics.median(first):.0f} ms, p95 {1000 * percentile(first, 0.95):.0f} ms | "
          f"whole reply p50 {statistics.median(total):.2f} s, p95 {percentile(total, 0.95):.2f} s | {statistics.median(rate):.0f} tokens a second after the first")


def main():
    chat = Chat()
    with ToolClient() as client:
        specs = client.specs()
    prompts = []
    for number, item in enumerate(GOLD):
        task = question(number, item[0])
        base = [{"role": "system", "content": PROMPT}, *EXAMPLES, {"role": "user", "content": task}]
        prompts.append(chat.tokenizer.apply_chat_template(base, tools=specs, add_generation_prompt=True, tokenize=False))
        call = '<tool_call>\n{"name": "search_lessons", "arguments": {"query": "%s"}}\n</tool_call>' % item[0].replace('"', "")
        second = base + [{"role": "assistant", "content": call}, {"role": "tool", "content": "sql-ctes | Readable queries with CTEs | https://datafromzero.github.io/sql/ctes/"}]
        prompts.append(chat.tokenizer.apply_chat_template(second, tools=specs, add_generation_prompt=True, tokenize=False))
    one_request(prompts[0])  # warm-up, dropped
    sequential = [one_request(prompt) for prompt in prompts]
    summary("one at a time, prefix shared ", sequential)
    # The server keeps the computed prefix of the last prompt and re-uses what the next prompt shares with it. A text in front of every prompt makes each one new to the server:
    # the longest wait a first question can meet, because the whole prompt is read again.
    prompts = [f"Request {number}.\n" + prompt for number, prompt in enumerate(prompts[::2] * 2)]
    cold = [one_request(prompt) for prompt in prompts[:20]]
    summary("one at a time, nothing shared", cold)
    results = []
    lock = threading.Lock()

    def worker(chunk):
        for prompt in chunk:
            row = one_request(prompt)
            with lock:
                results.append(row)

    started = time.perf_counter()
    threads = [threading.Thread(target=worker, args=(prompts[20:][i::4],)) for i in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall = time.perf_counter() - started
    summary("four at once, nothing shared", results)
    print(f"four at once: {len(results)} requests in {wall:.1f} s wall, against {sum(row[1] for row in cold):.1f} s one at a time (same kind of prompt, nothing shared)")


if __name__ == "__main__":
    main()
