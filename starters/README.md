# Starters

Starter repositories for the career tracks, built here and published by the owner as public repositories.

| Folder | Becomes | Track |
| --- | --- | --- |
| `de-pipeline/` | `https://github.com/datafromzero/de-pipeline-starter` | Data Engineer |
| `de-pipeline-checkpoints/` | its Git history and the tags the lessons name | Data Engineer |
| `ml-starter/` | `https://github.com/datafromzero/ml-starter` | Machine Learning Engineer |
| `ml-starter-checkpoints/` | its Git history and the tags the lessons name | Machine Learning Engineer |

These folders are code, not site content: the site build, the spelling check and the links check do not read them
(`cspell.json` and `.markdownlint-cli2.jsonc` ignore `starters/`).

## Publishing `de-pipeline-starter`

The repository exists at `https://github.com/datafromzero/de-pipeline-starter`, with `main` and every tag from `de-01-start` to
`de-18-done` pushed (`de-15-start` is the pushed `de-14-done`). Owner checks in real GitHub Codespaces, 2026-11-24 and 25: at DE5
`uv run pytest -q` passed (16 passed, 1 skipped); at DE14 pytest gave 22 passed and 1 skipped, `ci/dbt_ci.sh` ended with PASS=46
and `airflow dags test` ended in state success; at DE18 Java 21 was present (from the dev container feature), pytest passed,
`scripts/clean_clone_check.sh` ended with PASS=46 and exit 0, `fetch_app_events` read 13,041,745 bytes and 177,379 events, and the
Spark job `events_by_name` ran 4 jobs with matching counts. Not tested, or not reported: GitHub Actions itself (DE14; only the script it calls was run),
Windows with WSL2, macOS, and an older codespace after Codespaces: Rebuild Container (DE16 tells such a learner to fetch the new
`.devcontainer/devcontainer.json` from `de-16-done`).

DE16 adds `spark/`, with PySpark 4.3.0 and its own `uv.lock`: it needs Java 17, 21 or 25. The checkpoint `de-16-done` carries a
`.devcontainer/devcontainer.json` that installs Java 21 with the Dev Containers Java feature (`ghcr.io/devcontainers/features/java:1`,
option `version`); earlier checkpoints keep the old file. To publish a new checkpoint:

1. Build the history in a folder that does not exist yet: `python3 starters/de-pipeline-checkpoints/make_history.py ../de-pipeline-build`.
   Every commit has the same author and date, so the commits of lessons 1 to 5 get the hashes of the repository on GitHub;
   the script stops if they do not (`PUBLISHED` in the script lists the hashes, and also those of lessons 6 to 10, which later lessons build on and which no longer change), because a change to a published checkpoint
   would not be a fast-forward. Add the hash of each new lesson to `PUBLISHED` once it is pushed.
2. In that folder, add the repository as a remote and push, with the tags: `git remote add origin https://github.com/datafromzero/de-pipeline-starter.git`,
   then `git push origin main --tags` (a fast-forward of the `main` that is there).
3. Open a codespace on the repository and run `uv run pytest -q`; for DE7 and DE8 also `cd airflow`, `uv sync`, `source env.sh`
   and `uv run pytest -q`.

Before the push, run `python3 starters/de-pipeline-checkpoints/check_lessons.py`. It covers every `python`, `markdown`, `sql`,
`yaml`, `json` and `toml` block of the lessons DE1 to DE18 (DE6 is two lessons, DE6 and DE6b, and DE11 is two, DE11 and DE11b): a block outside an exercise must equal a checkpoint file or be a piece of
one, or the script fails; blocks inside an exercise (task code, half-solutions, solutions, flawed code) are matched when they
can be and listed when they cannot. It also reads every `bash` block: a `git show de-NN-done:PATH`, a `python -m pipeline.NAME`
and a `scripts/NAME.py` must name a file that exists. It does not check `console` output or the exercise solutions: run those
in a clean clone built by `make_history.py`.

## Publishing `ml-starter`

The repository exists at `https://github.com/datafromzero/ml-starter` (created by the owner, 2026-11-25), with `main` and the
tags `mle-02-start`, `mle-02-done`, `mle-03-start` and `mle-03-done` pushed (hashes in `PUBLISHED`; the owner pushed the tags from a
codespace because the proxy of the writing environment refuses tag pushes). Owner check in a real GitHub codespace, 2026-11-25: at
`mle-03-done` `uv run pytest -q` gave 14 passed on Python 3.13, with one warning from MLflow's own code (an SQLAlchemy
`SADeprecationWarning` about the `noload` loader strategy; harmless, not from the lesson code).

1. Build the history in a folder that does not exist yet: `python3 starters/ml-starter-checkpoints/make_history.py ../ml-starter-build`.
   Every commit has the same author and date, so a rebuild gives the same hashes; `PUBLISHED` in the script is empty until the first
   push. Then add the hash of each pushed lesson to it, so that a later change to a published checkpoint stops the script.
2. In that folder: `git remote add origin https://github.com/datafromzero/ml-starter.git`, then `git push origin main --tags`.
3. Open a codespace on the repository and run `uv run pytest -q` at `mle-03-done` (14 tests pass here; MLflow adds about 100 packages).

Before the push, run `python3 starters/ml-starter-checkpoints/check_lessons.py`. It covers every `python`, `toml`, `json`, `sql`, `yaml`
and `markdown` block of the lessons MLE2 and MLE3: a block outside an exercise must equal a checkpoint file or be a piece of one. It
also reads every `bash` block for the files it names. It does not check `console` output or exercise solutions: run those in a clean
clone built by `make_history.py`. Checked here on Linux with uv 0.11.32 and Python 3.13.18; not on Windows, macOS or in a codespace.

### New checkpoints: MLE13 to MLE16 (drafts, not pushed)

`make_history.py` now builds six lessons (`LESSONS = [2, 3, 13, 14, 15, 16]`), and `PUBLISHED` still holds only the starter and lessons 2 and 3, whose hashes a rebuild reproduces. The owner pushes these tags from a codespace, in this order, after `git push origin main`:

| Tag | What it holds |
| --- | --- |
| `mle-13-start` | the same commit as the pushed `mle-03-done` |
| `mle-13-done` | the service (`serve.py`, `export.py`), its tests, `Dockerfile`, `.dockerignore`, `scripts/person.json`, `scripts/compare_service.py`, and `pyproject.toml` and `uv.lock` with `fastapi`, `uvicorn`, `skops` and the dev dependency `httpx2` |
| `mle-14-start`, `mle-14-done` | the request log, the monitor, the rollback command, the replay script, the quality gate and `docs/rollback_plan.md`; `serve.py` and `tests/test_serve.py` are replaced |
| `mle-15-start`, `mle-15-done` | `reference/mle15_reference.py`, the reference answer of the simulation |
| `mle-16-start`, `mle-16-done` | `reference/capstone_classical.py` and the folder `llm/` (own `pyproject.toml` and `uv.lock` with PyTorch 2.15.0 from the CPU index, `rag.py`, `questions.py`, `reference/`) |

For example: `git push origin mle-13-start mle-13-done mle-14-start mle-14-done mle-15-start mle-15-done mle-16-start mle-16-done`. Then add the hashes of lessons 13 to 16 to `PUBLISHED`.

Notes. FastAPI 0.165.0, uvicorn 0.54.0 and skops 0.16.0 were already in the lock file through MLflow 3.18.0; the new packages are `httpx2` 2.16.2 with `httpcore2` and `truststore` (Starlette's test client prefers `httpx2`). The `Dockerfile` was built and run on Docker Engine 29.9.2 (`python:3.13-slim`) with host networking for the build on the writing machine; not run on Docker Desktop, Windows, macOS or in a codespace, and no image was pushed or deployed. The `llm/` folder needs about 6 GB of memory and downloads about 3.1 GB of models; run one language-model process at a time. `check_lessons.py` now covers MLE2, MLE3 and MLE13 to MLE16 (`dockerfile` blocks too). Capture the `console` blocks in a clean clone as before.

### Upgrade checkpoints: the sections of MLE13 and MLE14, MLE14b, MLE31 and MLE33 (pushed 2026-12-07)

The owner pushed the branch `plus` and its eight tags from a codespace of `ml-starter` on 2026-12-07 (`git push origin plus mle-13-plus-done mle-14-plus-done mle-14b-start mle-14b-done mle-31-start mle-31-done mle-33-start mle-33-done`); `main` was already `856860b` and did not move. A fresh clone gave the same nine hashes as a rebuild, `git show mle-13-plus-done:.env.example` works, and `uv run pytest` at `mle-33-done` without the `llm` and `agent` groups passed 75 tests. The five commits of `plus` are now in `PUBLISHED`, so a rebuild stops if one of them changes.

These live on a second branch, `plus`, that `make_history.py` builds from the commit of `mle-14-done`, so the hashes in `PUBLISHED` (starter, lessons 2, 3 and 13 to 16) are unchanged: a rebuild still reproduces them, and it stops if it does not. Push the branch with `main` (`git push origin main plus --tags`), or a clone does not fetch the tags, which sit on commits that only `plus` holds. Each folder holds only the files the lesson adds or replaces, and the later ones build on the earlier ones.

| Tag | What it holds |
| --- | --- |
| `mle-13-plus-done` | `src/ml_starter/secure.py` and its tests (the token from the environment), `.env.example`, and the folder `service/` (its own `pyproject.toml` and `uv.lock`, a multi-stage `Dockerfile` and `Dockerfile.dockerignore`) |
| `mle-14-plus-done` | the optional dependency group `llm` (`pyproject.toml`, `uv.lock`), `answerer.py`, `golden.py`, `tracing.py`, `scripts/trace_requests.py`, `.gitignore` with `corpus/` |
| `mle-14b-start`, `mle-14b-done` | the workflow `.github/workflows/eval-gate.yml`, `prompts/answerer.txt`, `prompts.py`, `rollout.py`, the gate, shadow, canary and rollback scripts, `docs/rollout_plan.md` |
| `mle-31-start`, `mle-31-done` | `compose.yml`, `nginx.conf`, the cold-start, Locust and cost scripts, the dependency group `load`, `secure.py` replaced (a token from a file too) |

`mle-14b-start` is the commit of `mle-14-plus-done`, and `mle-31-start` the commit of `mle-14b-done`. The lessons tell a reader of MLE13 or MLE14 to catch up with `mle-13-done` or `mle-14-done`, as before. Run `python3 starters/ml-starter-checkpoints/check_lessons.py`: it reads the folders of this branch for the lessons MLE13, MLE14, MLE14b and MLE31.

Notes. The `llm` group needs the CPU PyTorch index (`[tool.uv.sources]`) and downloads the two models of `answerer.py` (revisions pinned there). A GitHub Actions run of `eval-gate.yml` was not made: the YAML was parsed and the script it calls was run here. The Docker files were built and run on Docker Engine 29.9.2 with host networking for the build on the writing machine, as for MLE13; `compose.yml` was run with Docker Compose 5.6.1; nothing was pushed or deployed.
