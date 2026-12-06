"""Show that a running service follows an alias: one process answers, the alias is moved back, the same process answers again.

    uv run --group llm python scripts/rollback_demo.py 1

The argument is the version that @champion goes back to. Nothing is restarted between the two answers.
"""

import sys

from ml_starter import prompts
from ml_starter.answerer import Answerer
from ml_starter.rollout import PromptService

QUESTION = "What does PARTITION BY do inside OVER?"


def main():
    service = PromptService(Answerer(), share=0)  # share 0: every request goes to @champion
    before = service.ask("demo-1", QUESTION)
    print(f"before: prompt version {before['prompt_version']} answered {before['answer']!r}")
    prompts.set_alias("champion", sys.argv[1])
    after = service.ask("demo-1", QUESTION)
    print(f"after moving @champion to version {sys.argv[1]}: prompt version {after['prompt_version']} answered {after['answer']!r}")


if __name__ == "__main__":
    main()
