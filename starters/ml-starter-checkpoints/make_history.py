"""Build the Git history of the ML starter, with the checkpoint tags of the lessons that work in it.

    python3 starters/ml-starter-checkpoints/make_history.py TARGET_DIR

TARGET_DIR must not exist. It becomes a repository whose `main` is the state after the last lesson,
with these tags (the lessons say "check out mle-03-start to catch up"):

    mle-02-start                     the starter as the learner first clones it
    mle-NN-done                      the starter after lesson MLE NN, with the files the lesson saves
    mle-NN-start                     the same commit as the done tag of the lesson before it

Only lessons that work in the repository have a folder: MLE2, MLE3 and MLE13 to MLE16 (the others work in Colab notebooks).

The upgrades of 2026-12 (a section in MLE13 and MLE14, the lessons MLE14b, MLE31 and MLE33) live on a second branch, `plus`, that starts at `mle-14-done`,
so the published commits above are untouched and a learner of MLE13 does not see the files of later lessons:

    mle-13-plus-done                 mle-14-done and the files of the MLE13 section (secrets, the smaller image)
    mle-14-plus-done                 and the files of the MLE14 section (the answerer, tracing)
    mle-14b-done, mle-14b-start      MLE14b (the start tag is the commit of mle-14-plus-done)
    mle-31-done,  mle-31-start       MLE31 (the start tag is the commit of mle-14b-done)
    mle-33-done,  mle-33-start       MLE33 (the start tag is the commit of mle-31-done)

The branch `plus` must be pushed with `main` (a tag on a commit that no pushed branch holds is not fetched by a clone).
The files of each lesson are the folder `mle-NN-done/` next to this script: only the files the lesson adds or
replaces. The lesson pages quote them, and `check_lessons.py` compares every quoted block.

Every commit has the same author and date (below), so a rebuild gives the same hashes. `PUBLISHED` holds the hashes of
commits that were pushed; the script stops if a rebuild of a published lesson gives another one, because the files of a
published checkpoint never change (a change would not be a fast-forward of what learners already cloned). The starter (lesson 0) was pushed on
2026-11-25; lessons 2, 3 and 13 to 16 were rebuilt and force-pushed on 2026-11-26; the branch plus and its tags were pushed on 2026-12-07.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STARTER = HERE.parent / "ml-starter"
LESSONS = [2, 3, 13, 14, 15, 16]  # the lessons of the track that have a checkpoint folder, in order; add each new one here
# The folders of the branch `plus`, in order, with the start tag that points at the commit before them (None: no start tag).
EXTRA = [("13-plus", None), ("14-plus", None), ("14b", "mle-14b-start"), ("31", "mle-31-start"), ("33", "mle-33-start")]
AUTHOR = ("johnha912", "johnha912@users.noreply.github.com")
DATE = "2026-11-25T12:00:00+0000"
# The commits whose files never change again, by lesson (the starter commit is key 0): add a lesson's hash once it is pushed.
PUBLISHED = {
    # Pushed to datafromzero/ml-starter on 2026-11-25.
    0: "0123560c9ba02a70f4a375677feb9b2dd2cb7c84",
    # Rebuilt on 2026-11-26: MLE2's example channel and MLE16's model changed, so every commit from lesson 2 on is
    # new; the owner force-pushed main and the tags, and earlier clones must clone again.
    2: "8266a2451b9d5839b291c4f30258aa716e698a18",
    3: "7a44e973b082e3135c99210ebf2f06c640b770d0",
    13: "356b4c674580042622a2472af847071bfcbc72d9",
    14: "dc1f4aca1f5b9f170c80288f68392a9f428e23ca",
    15: "b6a687db921a7cb97444f2fd8f0ee3795cefb264",
    16: "856860b21118563c62e06af017d3dc7054d1e82c",
    # The branch plus and its tags, pushed by the owner on 2026-12-07 (keys are the folder names of EXTRA).
    "13-plus": "688eecf60fb27ffe2bc13e0ebb355e68f6ba2405",
    "14-plus": "24c5ae84264902ed84757041389bb90a42249a58",
    "14b": "9632f8cd2e718cea14a7093aae00ffea258526dd",
    "31": "7a66ff1904147decad2842e1a57840c8e525e2b1",
    "33": "e931c31ac6534587c6b65cfc1476b8dee44390ff",
}
IGNORED = shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache", "*.pyc", "mlflow.db", "mlruns")


def git(target, *args):
    environment = {
        **os.environ,
        "GIT_AUTHOR_NAME": AUTHOR[0], "GIT_AUTHOR_EMAIL": AUTHOR[1], "GIT_AUTHOR_DATE": DATE,
        "GIT_COMMITTER_NAME": AUTHOR[0], "GIT_COMMITTER_EMAIL": AUTHOR[1], "GIT_COMMITTER_DATE": DATE,
    }
    command = ["git", "-c", "commit.gpgsign=false", *args]
    return subprocess.run(command, cwd=target, check=True, capture_output=True, text=True, env=environment).stdout.strip()


def keep_published(target, number):
    """Stop when a rebuild of an already published commit gives another hash."""
    if number in PUBLISHED and git(target, "rev-parse", "HEAD") != PUBLISHED[number]:
        sys.exit(f"The commit of lesson {number} is not the published one: a published checkpoint changed.")


def main(target):
    target = Path(target)
    if target.exists():
        sys.exit(f"{target} exists; choose a folder that does not")
    shutil.copytree(STARTER, target, ignore=IGNORED)
    git(target, "init", "-b", "main")
    git(target, "add", "-A")
    git(target, "commit", "-m", "Starter for the Machine Learning Engineer track")
    keep_published(target, 0)
    git(target, "tag", f"mle-{LESSONS[0]:02d}-start")
    for position, number in enumerate(LESSONS):
        shutil.copytree(HERE / f"mle-{number:02d}-done", target, dirs_exist_ok=True, ignore=IGNORED)
        git(target, "add", "-A")
        git(target, "commit", "-m", f"MLE{number} done")
        keep_published(target, number)
        git(target, "tag", f"mle-{number:02d}-done")
        if position + 1 < len(LESSONS):
            git(target, "tag", f"mle-{LESSONS[position + 1]:02d}-start")
    git(target, "checkout", "-b", "plus", f"mle-{LESSONS[3]:02d}-done")
    for name, start_tag in EXTRA:
        if start_tag:
            git(target, "tag", start_tag)
        shutil.copytree(HERE / f"mle-{name}-done", target, dirs_exist_ok=True, ignore=IGNORED)
        git(target, "add", "-A")
        git(target, "commit", "-m", f"MLE{name.replace('-plus', '')} upgrade done" if name.endswith("plus") else f"MLE{name} done")
        keep_published(target, name)
        git(target, "tag", f"mle-{name}-done")
    git(target, "checkout", "main")
    print(f"Built {target} with the tags " + ", ".join(f"mle-{n:02d}-done" for n in LESSONS) + f" and mle-{LESSONS[0]:02d}-start, and on the branch plus: " + ", ".join(f"mle-{n}-done" for n, _ in EXTRA) + ".")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
