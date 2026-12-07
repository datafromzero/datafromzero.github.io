"""The gate of the lesson assistant: run the golden tasks through the agent (or the baseline) and fail when too few pass.

    uv run --group llm --group agent python scripts/agent_gate.py prompts/lesson_assistant.txt            the 20 golden tasks, the gate of the pull request
    uv run --group llm --group agent python scripts/agent_gate.py prompts/lesson_assistant.txt --dev      the 16 development tasks, to set the floors
    uv run --group llm --group agent python scripts/agent_gate.py --baseline                              the retrieval answerer of lesson MLE9, same tasks, same grader
    uv run --group llm --group agent python scripts/agent_gate.py --chain                                 the fixed chain of lesson MLE12b, same tasks, same grader

The served model must be answering at LLM_URL (scripts/serve_model.sh). Two floors, each set once on the development tasks with the prompt that is live and
written below with the date and the count they came from: tasks that pass both halves (the answer), and tasks whose calls were the right ones (the trajectory).
The exit code is 0 when both counts reach their floors, which is all a CI job needs.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

from ml_starter.lessonagent import EXAMPLES, PROMPT, Chat, run_agent, run_chain
from ml_starter.lessongolden import DEV, GOLD, first_ok, paired_interval, question, right_calls, task_ok, where_ok
from ml_starter.lessonrag import LessonRag
from ml_starter.lessons import Embedder, LessonStore
from ml_starter.toolclient import ToolClient

# The floors are set once, on the development tasks, and the golden tasks only say yes or no. A floor that is moved to let a change through is no longer a floor.
# Set on 2026-12-06 on the 16 development tasks with granite-4.0-350m and this prompt: 4 tasks passed both halves and 4 had the right calls. A floor is that count minus
# 2 tasks for the noise of 16 tasks (a rate of 4 in 16 moves by about 2 tasks from one draw of tasks to the next). It is a floor against getting worse, not a bar
# for shipping: the bar of the capstone is far higher, and a better model or prompt raises these two numbers in the same pull request, on the development tasks.
# Order of events, for honesty: the two numbers were written into this file after the first golden run had printed 2 of 20. The rule above gives 2 from the development
# count as well, so the value did not change, but your own floors should be written before your first golden run.
FLOOR = 2  # the tasks that pass both halves
TRAJECTORY_FLOOR = 2  # the tasks with the right calls
PRICE_IN, PRICE_OUT = 1.00, 5.00  # dollars per million tokens: assumed, not any provider's price (the prices of lesson MLE8)


def dollars(tokens_in, tokens_out):
    return (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1_000_000


def run_all(items, system, store, chat, tools=None):
    """One result for each task: the answer, the calls that ran (agent only), the tokens in and out and the seconds."""
    results = []
    if system == "baseline":
        baseline = LessonRag(store, Embedder(), chat)
        for number, item in enumerate(items):
            reply = baseline.answer(question(number, item[0]))
            results.append({"answer": reply["answer"], "calls": None, "tokens_in": reply["prompt_tokens"], "tokens_out": reply["completion_tokens"], "seconds": reply["seconds"], "stopped": "finished"})
    else:
        with ToolClient() as client:
            specs = client.specs()
            for number, item in enumerate(items):
                if system == "chain":
                    state = run_chain(question(number, item[0]), chat, client.call)
                else:
                    state = run_agent(question(number, item[0]), chat, specs, client.call, system=system_text(tools), examples=EXAMPLES)
                results.append({"answer": state["answer"], "calls": state["calls"], "tokens_in": state["tokens_in"], "tokens_out": state["tokens_out"], "seconds": state["seconds"],
                                "stopped": state["stopped"], "steps": state["steps"], "rejected": state["rejected"]})
    return results


def system_text(prompt):
    return prompt or PROMPT


def report(items, results, store, system):
    """Print one line for each task and the summary; return (tasks passed, tasks with the right calls)."""
    both = [task_ok(item, r["answer"], store) for item, r in zip(items, results)]
    where = [where_ok(item, r["answer"], store) for item, r in zip(items, results)]
    first = [first_ok(item, r["answer"], store) for item, r in zip(items, results)]
    path = [right_calls(item, r["calls"], store) if r["calls"] is not None else None for item, r in zip(items, results)]
    for number, (item, r) in enumerate(zip(items, results), start=1):
        calls = "-" if r["calls"] is None else ",".join(name for name, _ in r["calls"]) or "none"
        print(f"{number:2d} {'pass' if both[number - 1] else 'FAIL'} where {'yes' if where[number - 1] else 'no '} first {'yes' if first[number - 1] else 'no '} | {r['seconds']:5.1f} s | {calls:45s} | {item[0]}")
    count = len(items)
    print(f"{system}: {sum(both)} of {count} tasks pass both halves; the lesson is named in {sum(where)}; the prerequisites are right in {sum(first)}")
    if system == "agent":
        print(f"right calls in {sum(path)} of {count}; stopped by {dict((why, sum(r['stopped'] == why for r in results)) for why in ('finished', 'max_steps', 'max_tokens', 'max_seconds'))}; "
              f"{sum(r['rejected'] for r in results)} calls rejected by the check")
    print(f"mean {statistics.mean(r['tokens_in'] for r in results):.0f} tokens in and {statistics.mean(r['tokens_out'] for r in results):.0f} out; "
          f"${1000 * statistics.mean(dollars(r['tokens_in'], r['tokens_out']) for r in results):.2f} for 1,000 questions at the assumed prices; median {statistics.median(r['seconds'] for r in results):.1f} s")
    return both, where, first, path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt_file", nargs="?")
    parser.add_argument("--dev", action="store_true", help="the development tasks, and do not apply the floors")
    parser.add_argument("--baseline", action="store_true", help="the answerer of lesson MLE9 instead of the agent")
    parser.add_argument("--save", help="write one line of result for each task to this JSON file, for scripts/compare_systems.py")
    parser.add_argument("--chain", action="store_true", help="the fixed chain of lesson MLE12b instead of the agent")
    arguments = parser.parse_args()
    items = DEV if arguments.dev else GOLD
    store = LessonStore(read_only=True)
    prompt = Path(arguments.prompt_file).read_text().strip() if arguments.prompt_file else None
    system = "baseline" if arguments.baseline else "chain" if arguments.chain else "agent"
    results = run_all(items, system, store, Chat(), prompt)
    both, where, first, path = report(items, results, store, system)
    if arguments.save:
        rows = [{"topic": item[0], "lesson": item[1], "pass": bool(b), "where": bool(w), "first": bool(f), "right_calls": p, "seconds": r["seconds"], "tokens_in": r["tokens_in"],
                 "tokens_out": r["tokens_out"], "answer": r["answer"]} for item, r, b, w, f, p in zip(items, results, both, where, first, path)]
        Path(arguments.save).write_text(json.dumps(rows, indent=1))
    if arguments.dev or arguments.baseline or arguments.chain:
        return 0
    print(f"the floors are {FLOOR} tasks and {TRAJECTORY_FLOOR} right trajectories")
    return 0 if sum(both) >= FLOOR and sum(path) >= TRAJECTORY_FLOOR else 1


if __name__ == "__main__":
    sys.exit(main())
