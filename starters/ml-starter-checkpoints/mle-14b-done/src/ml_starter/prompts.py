"""The instruction of the answerer as a versioned thing, kept in the registry that holds the models of lesson MLE3.

    uv run python -m ml_starter.prompts list
    uv run python -m ml_starter.prompts register FILE   put the text of FILE in the registry as the next version
    uv run python -m ml_starter.prompts alias NAME N    point the alias NAME (champion or candidate) at version N

The service never reads a prompt file: it asks for `prompts:/answerer@champion` and gets whatever version the alias names at that moment.
"""

import argparse
import os
from pathlib import Path

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")  # one line of advice that MLflow logs on import

import mlflow  # noqa: E402

from ml_starter.answerer import PROMPT_V1  # noqa: E402
from ml_starter.train import TRACKING_URI  # noqa: E402

NAME = "answerer"


def open_registry(uri=None):
    """Point MLflow at the store of lesson MLE3: the prompts live beside the models."""
    mlflow.set_tracking_uri(uri or TRACKING_URI)


def register(text, message):
    """Put the text in the registry as a new version of the prompt and return its number."""
    open_registry()
    return mlflow.genai.register_prompt(name=NAME, template=text, commit_message=message).version


def set_alias(alias, version):
    """Point an alias at a version. Several aliases may point at one version; an alias points at one."""
    open_registry()
    mlflow.genai.set_prompt_alias(NAME, alias=alias, version=int(version))


def load(alias="champion"):
    """The version number and the text the alias names now. A cache of 0 seconds means the registry is asked on every call."""
    open_registry()
    prompt = mlflow.genai.load_prompt(f"prompts:/{NAME}@{alias}", cache_ttl_seconds=0)
    return int(prompt.version), prompt.template


def versions():
    """Every version as (number, commit message, aliases), oldest first."""
    open_registry()
    found, number = [], 1
    while True:
        try:
            prompt = mlflow.genai.load_prompt(f"prompts:/{NAME}/{number}", cache_ttl_seconds=0)
        except mlflow.exceptions.MlflowException:
            return found
        found.append((number, prompt.commit_message, sorted(prompt.aliases)))
        number += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["list", "register", "alias"])
    parser.add_argument("first", nargs="?")
    parser.add_argument("second", nargs="?")
    arguments = parser.parse_args()
    if arguments.command == "list":
        for number, message, aliases in versions():
            print(f"version {number}  {message}  " + " ".join(f"@{alias}" for alias in aliases))
    elif arguments.command == "register":
        print(f"Registered version {register(Path(arguments.first).read_text().strip(), arguments.second or Path(arguments.first).name)}")
    else:
        set_alias(arguments.first, arguments.second)
        print(f"@{arguments.first} now names version {load(arguments.first)[0]}")


if __name__ == "__main__":
    main()
