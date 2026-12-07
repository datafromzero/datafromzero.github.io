"""The agent loop of lesson MLE12b for the lesson assistant: the model asks for tools, the code checks every call, a client runs it on the MCP server, a budget stops the loop.

    uv run --group llm --group agent python -m ml_starter.lessonagent "Where is the LEFT JOIN taught and what must I know first?"

The model is the one that is served (see scripts/serve_model.sh): `chat` renders the prompt with the chat template of `granite-4.0-350m`, so that the tool list
is written in the model's own format, and sends it to the server's /v1/completions at temperature 0. The tools are the three of `ml_starter.lesson_mcp`.
"""

import json
import os
import re
import sys
import time
import urllib.request
from typing import Annotated, Literal, TypedDict, Union

from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from ml_starter.answerer import LLM_NAME, LLM_REVISION

LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8123")
END_MARK = "<|end_of_text|>"
# The instruction of the assistant. It is a file of the repository's own (prompts/lesson_assistant.txt) once lesson MLE14b's registry holds it; this is its first text.
PROMPT = ("You answer one question: where a topic is taught on the site and what must be learned first. "
          "First call search_lessons with the topic. Then call prerequisites with the lesson_id of the best match. "
          "Then answer in one or two sentences with the lesson's title and the titles of its prerequisites, using only what the tools returned. "
          "If search_lessons finds no lesson, say that no lesson teaches the topic.")


# One worked exchange for each of the two cases, written as earlier turns of the conversation, so that the model sees the three steps done once. The lessons are not in the
# development or golden tasks, and the tool results are what the tools return for them.
EXAMPLES = [
    {"role": "user", "content": "Where is sorting rows taught, and what must I know first?"},
    {"role": "assistant", "content": '<tool_call>\n{"name": "search_lessons", "arguments": {"query": "sorting rows"}}\n</tool_call>'},
    {"role": "tool", "content": "sql-select-sort-limit | SELECT, ORDER BY and LIMIT | https://datafromzero.github.io/sql/select-sort-limit/#the-big-idea"},
    {"role": "assistant", "content": '<tool_call>\n{"name": "prerequisites", "arguments": {"lesson_id": "sql-select-sort-limit"}}\n</tool_call>'},
    {"role": "tool", "content": "sql-from-spreadsheet-to-sql | From a spreadsheet to SQL: your first queries"},
    {"role": "assistant", "content": "Sorting rows is taught in SELECT, ORDER BY and LIMIT. Learn first: From a spreadsheet to SQL: your first queries."},
    {"role": "user", "content": "Which lesson teaches tape drives, and what do I need to know before it?"},
    {"role": "assistant", "content": '<tool_call>\n{"name": "search_lessons", "arguments": {"query": "tape drives"}}\n</tool_call>'},
    {"role": "tool", "content": "no lesson matches this topic"},
    {"role": "assistant", "content": "No lesson teaches tape drives."},
]


class SearchLessons(BaseModel):
    """Search the published lessons of the site for a topic."""
    tool: Literal["search_lessons"]
    query: str


class LessonFrontmatter(BaseModel):
    """The front matter of one published lesson."""
    tool: Literal["lesson_frontmatter"]
    lesson_id: str


class Prerequisites(BaseModel):
    """The lessons to learn before one published lesson."""
    tool: Literal["prerequisites"]
    lesson_id: str


CALLS = [SearchLessons, LessonFrontmatter, Prerequisites]
CALL = TypeAdapter(Annotated[Union[tuple(CALLS)], Field(discriminator="tool")])  # one check for every tool: the "tool" field picks the model


class Budget(TypedDict):
    max_steps: int      # model calls
    max_tokens: int     # prompt tokens plus written tokens, summed over the calls of one run
    max_seconds: float  # wall-clock seconds of one run


BUDGET: Budget = {"max_steps": 5, "max_tokens": 4000, "max_seconds": 60.0}
BLOCK = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.S)  # the model writes each call between these two tags


def completions(prompt, max_new_tokens, url=LLM_URL):
    """One request to the served model at temperature 0: the text, the prompt tokens and written tokens as the server counts them, and the seconds."""
    body = json.dumps({"prompt": prompt, "max_tokens": max_new_tokens, "temperature": 0, "stop": [END_MARK]}).encode()
    request = urllib.request.Request(f"{url}/v1/completions", data=body, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=300) as reply:
        data = json.loads(reply.read())
    return {"text": data["choices"][0]["text"], "prompt_tokens": data["usage"]["prompt_tokens"], "completion_tokens": data["usage"]["completion_tokens"],
            "seconds": time.perf_counter() - started}


class Chat:
    """`chat(messages, tools)`: the chat template of the model renders the prompt, the server completes it."""

    def __init__(self, url=LLM_URL):
        from transformers import AutoTokenizer

        self.url = url
        self.tokenizer = AutoTokenizer.from_pretrained(LLM_NAME, revision=LLM_REVISION)

    def __call__(self, messages, tools=None, max_new_tokens=120):
        prompt = self.tokenizer.apply_chat_template(messages, tools=tools, add_generation_prompt=True, tokenize=False)
        return completions(prompt, max_new_tokens, self.url)


def new_state(task):
    return {"task": task, "calls": [], "rejected": 0, "steps": 0, "tokens_in": 0, "tokens_out": 0, "seconds": 0.0, "answer": "", "stopped": "", "trace": []}


def over(state, budget):
    """The name of the first budget that is used up, or an empty text."""
    if state["steps"] >= budget["max_steps"]:
        return "max_steps"
    if state["tokens_in"] + state["tokens_out"] >= budget["max_tokens"]:
        return "max_tokens"
    if state["seconds"] >= budget["max_seconds"]:
        return "max_seconds"
    return ""


def read_call(block):
    """One call block as a checked call: the model sometimes writes the arguments as a JSON text inside the JSON, so that text is read once more."""
    raw = json.loads(block)
    arguments = raw["arguments"]
    if isinstance(arguments, str):
        arguments = json.loads(arguments)
    return CALL.validate_python({"tool": raw["name"], **arguments})


def run_agent(task, chat, tools, act, budget=BUDGET, system=PROMPT, examples=()):
    """The loop: ask the model, check every call it wrote, run the ones that pass, show it the results, stop when a budget is used up. Returns the state."""
    state = new_state(task)
    messages = [{"role": "system", "content": system}, *examples, {"role": "user", "content": task}]
    started = time.perf_counter()
    while True:
        state["seconds"] = time.perf_counter() - started
        state["stopped"] = over(state, budget)  # the budgets are checked before every model call
        if state["stopped"]:
            return state
        reply = chat(messages, tools=tools)
        state["steps"] += 1
        state["tokens_in"] += reply["prompt_tokens"]
        state["tokens_out"] += reply["completion_tokens"]
        blocks = BLOCK.findall(reply["text"])
        row = {"step": state["steps"], "said": reply["text"].strip(), "results": [], "seconds": reply["seconds"]}
        state["trace"].append(row)
        if not blocks:  # no call: this reply is the answer
            state.update(answer=reply["text"].strip(), stopped="finished", seconds=time.perf_counter() - started)
            return state
        messages.append({"role": "assistant", "content": reply["text"].strip()})
        for block in blocks:
            try:
                call = read_call(block)
            except (ValueError, KeyError, TypeError, ValidationError) as problem:
                state["rejected"] += 1
                result = f"error: not a valid call ({type(problem).__name__})"
            else:
                arguments = call.model_dump(exclude={"tool"})
                result = act(call.tool, arguments)
                state["calls"].append((call.tool, arguments))
            row["results"].append(result)
            messages.append({"role": "tool", "content": result})


CHAIN_PROMPT = "Answer in one or two sentences, using only the lines below: name the lesson that teaches the topic and the lessons to learn first, by their titles."


def run_chain(task, chat, act):
    """The fixed chain of lesson MLE12b for the same task: the code searches, the code looks up the prerequisites of the best match, and one model call writes the sentence.
    The model chooses no step. When the search finds nothing, the code answers without calling the model."""
    state = new_state(task)
    started = time.perf_counter()
    found = act("search_lessons", {"query": task})
    state["calls"].append(("search_lessons", {"query": task}))
    if found.startswith("no lesson"):
        state.update(answer="No lesson teaches this topic.", stopped="finished", seconds=time.perf_counter() - started)
        return state
    best = found.splitlines()[0].split(" | ")
    needed = act("prerequisites", {"lesson_id": best[0]})
    state["calls"].append(("prerequisites", {"lesson_id": best[0]}))
    reply = chat([{"role": "system", "content": CHAIN_PROMPT},
                  {"role": "user", "content": f"Best lesson: {best[1]}\nLearn first:\n{needed}\n\nQuestion: {task}"}], max_new_tokens=80)
    state.update(steps=1, tokens_in=reply["prompt_tokens"], tokens_out=reply["completion_tokens"], answer=reply["text"].strip(), stopped="finished", seconds=time.perf_counter() - started)
    return state


def show(state):
    """The run as lines: step, what the model said (the first 100 characters), what came back (the first 60)."""
    for row in state["trace"]:
        print(row["step"], "|", row["said"][:100].replace("\n", " "), "|", " ; ".join(row["results"])[:60].replace("\n", " // "))
    print(f"stopped: {state['stopped']} | model calls {state['steps']} | tokens {state['tokens_in']} + {state['tokens_out']} | answer: {state['answer'][:120]!r}")


def main():
    from ml_starter.toolclient import ToolClient

    question = sys.argv[1] if len(sys.argv) > 1 else "Where is the LEFT JOIN taught and what must I know first?"
    with ToolClient() as tools:
        show(run_agent(question, Chat(), tools.specs(), tools.call))


if __name__ == "__main__":
    main()
