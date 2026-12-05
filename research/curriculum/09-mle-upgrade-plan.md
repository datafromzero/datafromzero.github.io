# ML Engineer upgrade plan: modern AI engineering (owner decision 2026-12-05)

Status: plan for the owner and the lead, written 2026-12-05. It specifies the decision "P2 plus Cloud-a" and does not
re-open it. Nothing here is lesson text. Every duration is a target: the real `duration` comes from
`scripts/lesson-duration.mjs` (D65) once a lesson is written. Every pin was read on 2026-12-05 and must be re-read and run
when the lesson is written (LESSON-STANDARD, "Open models, pinned").

Basis read for this plan: CLAUDE.md; SPEC D55 and D60 rows; `.claude/agents/LESSON-STANDARD.md` (shape, ML Engineer
sections); the frontmatter and `##`/`###` headings of all 26 files in `src/content/docs/ml-engineer/`; `starters/ml-starter/`
and `starters/ml-starter-checkpoints/`; `notebooks/ml-engineer/`; `src/lib/roadmap.ts`; `src/data/career-roadmaps.ts`;
research issue #118 (`research/issues/118-what-employers-will-hire-for-in-2026-and-beyond-demand-entry.md`).

## 1. What already exists (so the upgrade does not re-teach it)

| Topic of the upgrade | Already taught in | So the new text must |
|---|---|---|
| MCP tool definitions, `tools/call` params, server must validate input | MLE12 unit 5 and exercise 4 (`agents-tools-and-guardrails`) | run a real server and client, not explain the format again |
| Granite's own `<tool_call>` template | MLE12 names it and does not use it (LESSON-STANDARD, "MLE12's world") | use it in MLE12b, and say why MLE12 did not |
| Reading a trace | MLE12 unit 3 (a list of steps in memory) | MLE14 adds ids, spans, tokens, latency, cost |
| Quality gate as a pytest (AUC floor 0.68), rollback script and `docs/rollback_plan.md` | MLE14 unit 4, checkpoint `mle-14-done` (`rollback.py`, `test_quality_gate.py`) | MLE14b runs the same gate in CI and adds prompt versions, shadow and canary |
| Registry, versions, alias `champion` (MLflow, sqlite store) | MLE3 unit 2 (`mlflow==3.18.0`) | reuse; MLE14b adds the prompt registry of the same MLflow |
| Port and model file from the environment, image size (1.28 GB, venv 699 MB: pyarrow 165, scipy 81, duckdb 65, mlflow 51) | MLE13 unit 4 | MLE13's new section adds secrets and a smaller image, measured against 1.28 GB |
| int8 quantization with torchao, weight-memory arithmetic | MLE27 optional box (`gpus-on-free-tiers`) | MLE29 adds 4-bit and GGUF, batching, KV cache, time to first token |
| Cross-encoder reranking (`cross-encoder/ms-marco-MiniLM-L6-v2`, pinned revision), ANN recall, hybrid search | MLE25 (`embeddings-and-semantic-search-in-depth`) | MLE30 reuses that reranker inside a pipeline with a latency budget; reranking is not a new idea there |
| Model card | DS `model-interpretation-and-fairness` | MLE32 writes a system card for an LLM system, not a model card again |
| EU AI Act Article 4 (AI literacy) | core `what-stays-human` | MLE32 adds risk tiers only |
| GitHub Actions workflow, pinned actions by SHA, `setup-uv` | DE `ci-and-deployment-for-dbt` (checkpoint `de-14-done/.github/workflows/dbt-ci.yml`) | MLE14b copies the pattern (checkout v7.0.1, setup-uv v9.0.0 by SHA, uv 0.11.32) |

## 2. Slugs, codes and orders (all checked against `src/content/docs/**` and `src/redirects.ts`: no collision)

| Code | Order | Slug (`/ml-engineer/{slug}/`) | Title | short_title | Target min | Where |
|---|---|---|---|---|---|---|
| MLE12b | 125 | `agent-workflows-and-evaluation` | Agent workflows and how to evaluate them | Evaluating agents | 85 | Colab notebook |
| MLE14b | 145 | `ci-cd-for-ml-and-llm-apps` | CI/CD for ML and LLM apps: gates, versions and safe rollout | CI/CD for ML apps | 80 | ml-starter |
| MLE29 | 290 | `serving-an-open-model-efficiently` | Serving an open model efficiently | Serving open models | 110 | Colab (T4) + CPU |
| MLE30 | 300 | `rag-in-production` | RAG in production: real documents, a store, freshness and access | RAG in production | 120 | Colab notebook |
| MLE31 | 310 | `deploying-to-the-cloud` | Deploying an AI service to the cloud, measured on your laptop | Deploying to the cloud | 100 | ml-starter |
| MLE32 | 320 | `ai-in-an-organization` | AI in an organization: privacy, licenses, rules and risk | AI in an organization | 100 | Colab notebook |
| MLE33 | 330 | `production-ai-capstone` | Capstone 2: an agentic RAG system you can ship | Capstone 2 | 240 | ml-starter + Colab |

Codes and splits: MLE12b and MLE14b sit in the bands of MLE12 and MLE14, so by the rule in `SPLITS` (`src/lib/roadmap.ts`,
precedent DA8a/DA8b) the published lessons display as **MLE12a** and **MLE14a**. `SPLITS['ml-engineer']` becomes
`[[120, 125], [140, 145], [260, 265]]` and `tests/roadmap.test.ts` must pass. Prose that says "MLE12" or "MLE14" today
(about 10 lines: `text-embeddings-and-transformers` 3, `roadmaps/case-study` 3, `monitoring-drift-and-retraining` 1,
`serving-a-model-api` 1, `ml-capstone` 2) needs an owner call: keep (DA8 precedent kept DA8 text) or rename to the a-form.
Checkpoint tags: `mle-NN-done` assumes two digits; MLE14b needs `mle-14b-start/done`, so check
`starters/ml-starter-checkpoints/make_history.py` and `check_lessons.py` before writing.

## 3. New main-path lessons

### MLE12b `agent-workflows-and-evaluation` (order 125, 85 min, Colab)

- Objectives: (1) Choose a fixed workflow or an agent loop for a stated task, and set a step, token and time budget the
  loop cannot pass. (2) Publish one tool as a small MCP server and call it from the notebook through an MCP client.
  (3) Score an agent on a golden task set: task success, and trajectory checks (right tool, right arguments, no forbidden
  tool). (4) Report cost per task beside success.
- Units (3 new ideas): 1. *Workflow or agent*: the same task as a fixed chain and as MLE12's loop; state carried as a
  typed dict; budgets that stop the loop (max steps, max tokens, wall-clock seconds). 2. *A tool behind MCP*: one tool of
  MLE12's cafe-orders world (`order_total`) in `server.py` (`MCPServer`, `@mcp.tool()`), launched by the client as a stdio
  subprocess; Granite 4.0 1B called with `tools=` in `apply_chat_template` and its `<tool_call>` block parsed and checked
  by the pydantic models of MLE12. 3. *Evaluating agents*: 16 golden tasks written before any run (expected final answer,
  expected tool sequence, forbidden tools), trajectory checks as plain functions, success with a count and an exact interval
  (MLE10's method; not MLE26's, which is deep dive), tokens and cost per task at MLE8's assumed $1.00 / $5.00 per million.
- Tools: `ibm-granite/granite-4.0-1b` at the track revision `6a7381ba...` (card: tool calling through `tools=` and
  `<tool_call></tool_call>` tags); `transformers` 5.24.1 and `torch` as the track's Kaggle record; `mcp` 2.3.0 (PyPI,
  2026-10-02, MIT, "Model Context Protocol a Series of LF Projects, LLC"); `pydantic` 2.14.4 (MLE2 pin).
- Learner runs: the 16 tasks through the agent with the tool served by MCP. Printed numbers to recheck: success k of 16,
  tasks with a forbidden call, mean steps, tokens and cost per task; one trace where success was right for the wrong
  trajectory (the reason trajectory checks exist).
- Prerequisites: `ml-engineer-agents-tools-and-guardrails`, `ml-engineer-llm-and-rag-evaluation`.
- Out of scope: multi-agent systems, planning research, LangGraph or any framework (MLE12's box covers vocabulary),
  remote MCP over HTTP with auth, long-term memory stores.

### MLE14b `ci-cd-for-ml-and-llm-apps` (order 145, 80 min, ml-starter)

- Objectives: (1) Run the evaluation gates on every pull request with a workflow, and read what a red check proves.
  (2) Version a prompt beside the model in a registry and point aliases at the live and the candidate versions.
  (3) Roll out a candidate safely: shadow, then canary, with a rollback trigger written first. (4) Roll back by moving an
  alias, and show the service picked it up.
- Units (3 new ideas): 1. *An eval gate in CI*: `.github/workflows/eval-gate.yml` on `pull_request` runs MLE14's AUC
  gate and an LLM golden-set gate (MLE10's 16 questions, a floor written first) on `granite-4.0-350m`; checked locally
  first, as DE14 does (parse the YAML, run the same script); the push is optional. 2. *Prompts and models as versions*:
  `mlflow.genai.register_prompt` / `load_prompt("prompts:/{name}@{alias}")` beside MLE3's model registry; the service reads
  the alias, never a file path. 3. *Safe rollout*: shadow (candidate answers MLE14's logged requests, nothing returned to
  users, compare offline), canary (route a fixed share by a hash of the request id, so the split repeats), rollback by
  moving `champion` back (reuses MLE14's `rollback.py` and plan).
- Tools: `mlflow` 3.18.0 (PyPI 2026-11-03; already pinned by MLE3; Databricks, Apache 2.0; prompt registry documented at
  mlflow.org); GitHub Actions (`ubuntu-latest`: 4 CPU / 16 GB for public repositories, 2 / 8 for private, free on public);
  `actions/checkout` v7.0.1 and `astral-sh/setup-uv` v9.0.0 by SHA (DE14 pins); `pytest` 9.2.0.
- Learner runs: the gate locally, then a harmless-looking prompt edit that fails it; a canary over 1,000 logged request
  ids. Printed numbers: AUC vs 0.68; golden pass count vs floor; requests routed to the candidate (exact, from the hash);
  the alias version before and after rollback.
- Prerequisites: `ml-engineer-monitoring-drift-and-retraining`, `ml-engineer-experiment-tracking-and-reproducibility`,
  `ml-engineer-llm-and-rag-evaluation`, `core-git-branches-and-pull-requests`.
- Out of scope: Kubernetes rollout objects, feature flags services, DVC, blue-green infrastructure, online A/B statistics
  (core A/B lessons), any paid CI.
- Decision needed: the starter has no LLM dependencies before MLE16 (Half B lives in `mle-16-done/llm/`, 1B model, about
  10 GB peak). Recommendation: an optional dependency group `llm` (torch, transformers, sentence-transformers,
  `granite-4.0-350m`) added at MLE14 (see 4.4) and reused by MLE14b and MLE16 Half B. CI time for 16 questions on a
  4-CPU runner is not measured yet.

## 4. Upgrades to published lessons (one new section each, 10 to 20 min; no new prerequisites)

### 4.1 MLE8 `llm-apis-and-structured-output` (+15 min, Colab): streaming, context and token budget, prefix caching
- Objectives added: measure time to first token against total time with streaming; fit a request into a context window
  with a written token budget; reuse a computed prefix and measure the saving.
- Section: `TextIteratorStreamer` with Granite 1B (time to first token, tokens a second); count tokens of system prompt,
  history, context and question with the model's tokenizer and cut history to a budget (card: 128K context; the budget is
  about memory and cost, not the window); compute the cache of the fixed system prompt once and reuse it for 8 questions
  (transformers KV-cache reuse), time with and without. Optional box: hosted APIs bill cached input tokens at a lower rate,
  with your own key (D60).
- Printed numbers: seconds to first token and total; tokens per part of the prompt; seconds for 8 questions with and
  without the reused prefix. Out of scope: server-side batching (MLE29), long-context benchmarks.

### 4.2 MLE9 `rag-retrieval-pipeline` (+15 min, Colab): metadata filters, re-index by hash, access control
- Objectives added: filter retrieval by a field of the source; re-embed only chunks whose content changed; keep a
  document a reader may not see out of retrieval, before the model reads anything.
- Section: chunk metadata from the lesson frontmatter (stage, slug, `status`, `reviewed`); filter before scoring; a SHA-256
  of each chunk's text decides what to re-embed between the corpus at tag `v1.0.0` and the same eight lessons today (a
  real diff, D60); role `learner` never retrieves a `status: draft` lesson (MLE28 `recommending-items` is a real draft).
- Printed numbers: chunks re-embedded out of the total; answers for one question with and without the role filter
  (abstain vs a draft citation). Out of scope: a database (MLE30), deletes and tombstones (MLE30), row-level security.

### 4.3 MLE13 `serving-a-model-api` (+15 min, ml-starter): secrets, image size, optional free-tier box
- Objectives added: read a secret from the environment and fail fast without it; keep secrets out of the image and the
  repository; make the image smaller and say what each saved megabyte was.
- Section: `API_TOKEN` checked at start-up (missing: exit with a clear message, never a default); `.dockerignore` and
  `.env` kept out (prove it: the file is absent in the container); runtime dependencies split from training ones (mlflow,
  pyarrow out of the image) and a multi-stage build; compare with 1.28 GB. Optional box "Run it on a free tier": see
  section 7, item 6, before writing it.
- Printed numbers: `docker image ls` size before and after; the start-up message without the secret.
  Out of scope: secret managers (MLE31 names them), auth schemes beyond a bearer token.

### 4.4 MLE14 `monitoring-drift-and-retraining` (+15 min, ml-starter): tracing an LLM request
- Objectives added: give one request one trace id and a span per step; record tokens, latency and cost per request; find
  the slow step from the trace, not from a guess.
- Section: MLflow Tracing (`@mlflow.trace`, spans for retrieve, prompt, generate, check) in the same 3.18.0 and sqlite store
  as MLE3; tokens in and out per span; cost at MLE8's assumed prices; the trace id written into MLE14's request log so a
  drift row and a trace join. OpenTelemetry named as the standard MLflow exports to (`opentelemetry-sdk` 1.46.1, CNCF
  project, Apache 2.0), not installed.
- Printed numbers: per-span milliseconds for 5 requests; tokens and cost per request; the p50 and the slowest span.
- Needs the `llm` group decision of MLE14b (350M model on the laptop CPU). Out of scope: dashboards, OTLP collectors,
  sampling policies.

## 5. Deep dive: production AI (orders 290 to 330)

### MLE29 `serving-an-open-model-efficiently` (110 min, Colab T4 and CPU)
- Objectives: (1) Load Granite in 4-bit and in GGUF Q4_K_M and compare memory, speed and answers with the full model.
  (2) Batch requests and measure throughput against latency. (3) Show what the KV cache saves by turning it off.
  (4) Report time to first token, tokens a second, p50 and p95 latency for one setting you would ship.
- Units (3 new ideas): 1. *Fewer bits*: NF4 with bitsandbytes on the T4, GGUF from IBM on the CPU through llama.cpp; agreement
  of answers on MLE10's golden questions against the 16-bit model. 2. *Batching and the KV cache*: generate 1, 4, 16 requests
  at once; `use_cache=False` vs `True` on one long answer. 3. *Serving and measuring*: llama.cpp's OpenAI-compatible server
  with streaming; a small client measures TTFT and percentiles over 50 requests. vLLM in a read-only box (not run).
- Tools: bitsandbytes 0.50.2 (PyPI 2026-08-27, MIT; authors Tim Dettmers, maintainer Titus von Koeller; org
  `bitsandbytes-foundation`; NF4 needs compute capability 6.0+, T4 is 7.5: supported per the install guide);
  `ibm-granite/granite-4.0-1b-GGUF` (IBM, Apache 2.0; Q4_K_M 1.02 GB, Q8_0 1.74 GB, BF16 3.27 GB; card names llama.cpp build
  b11798) and `granite-4.0-350m-GGUF` (Q4_K_M 237 MB); llama.cpp release binary at that build, or `llama-cpp-python` 0.3.38
  (PyPI 2026-11-23, MIT, Andrei Betlen; prebuilt CPU wheels on its own index); vLLM 0.33.0 (box only; needs compute
  capability 7.5+, ships cu130 binaries only).
- Printed numbers: GPU memory for 16-bit vs NF4; tokens a second at batch 1, 4, 16; TTFT and p95 over 50 requests; golden
  agreement k of 16. Prerequisites: `ml-engineer-gpus-on-free-tiers`, `ml-engineer-llm-apis-and-structured-output`,
  `ml-engineer-serving-a-model-api`.
- Out of scope: writing kernels, speculative decoding, multi-GPU, AWQ/GPTQ (more makers to check), Ollama (maker not
  checked; not needed since the GGUF card's commands use llama.cpp).

### MLE30 `rag-in-production` (120 min, Colab)
- Objectives: (1) Ingest Markdown, HTML and PDF versions of the site's lessons with title, URL, section, status and date
  kept. (2) Store chunks and vectors in a database and search with a filter in SQL. (3) Handle an update and a delete so a
  stale or removed chunk is never cited. (4) Enforce access by role before retrieval, and measure what reranking buys under a
  latency budget.
- Units (3 new ideas): 1. *Real documents*: Markdown from the repo, HTML from the built site, PDF made from two lessons
  (a script in the repo prints them, CC BY 4.0, so D60 holds); headings become section metadata. 2. *A vector store in a
  database*: DuckDB `vss` HNSW index, `WHERE` filters, recall of the filtered HNSW query against an exact filtered scan
  (the docs do not say the filter is applied inside the index, so measure it); pgvector named in a box. 3. *Freshness,
  deletes and access*: content hash per chunk, `DELETE` then `PRAGMA hnsw_compact_index`, a renamed URL from
  `src/redirects.ts`, role filter. Reranking reuses MLE25's cross-encoder (not a new idea), now with a millisecond budget;
  `ibm-granite/granite-embedding-reranker-english-r2` (IBM, Apache 2.0, 149M, 8,192 tokens) in an optional comparison.
- Tools: `duckdb` 2.0.0 (starter pin; DuckDB Labs / DuckDB Foundation, Netherlands) with `vss` (experimental; HNSW only in
  memory unless `hnsw_enable_experimental_persistence`, no WAL recovery, FLOAT vectors only, deletes marked until compaction);
  `pypdf` 7.2.0 (PyPI 2026-11-26, BSD-3, Mathieu Fenniak, maintained by py-pdf); `all-MiniLM-L6-v2` (track pin).
- Printed numbers: chunks per format; recall at 10 of filtered HNSW vs exact; citations to a deleted chunk before and after;
  recall and milliseconds with and without the reranker. Prerequisites: `ml-engineer-embeddings-and-semantic-search-in-depth`,
  `ml-engineer-rag-retrieval-pipeline`, `ml-engineer-llm-and-rag-evaluation`.
- Out of scope: OCR and scanned PDFs, table extraction, a hosted vector database, Docling (IBM; heavier, could be an
  optional box later), GraphRAG.

### MLE31 `deploying-to-the-cloud` (100 min, ml-starter; Cloud-a: no account, no key)
- Objectives: (1) Describe a container deployment as config: image, environment, secrets, limits, health checks.
  (2) Explain autoscaling and cold starts, and measure a cold start locally. (3) Load-test the service and compute cost per
  1,000 requests from a published price sheet. (4) Say what changes on a real cloud and what does not.
- Units (3 new ideas): 1. *A deployment as configuration*: a compose file with CPU and memory limits, env and a secret
  file, health check; the same fields as a managed container service. 2. *Scaling and cold starts*: time from `docker run`
  to the first 200 from `/health` with the model loaded (the cold start); 1 vs 3 replicas behind a local proxy.
  3. *Cost per 1,000 requests*: Locust headless run gives requests a second and p95; vCPU-seconds and GiB-seconds per
  request times a price read from a provider's page on the day (dated, labeled an assumption, as MLE8 does).
- Tools: Docker (MLE13); `locust` 2.48.0 (PyPI 2026-12-02, MIT, Jonatan Heyman and Lars Holmberg; Python 3.11+; headless
  flags to confirm in its docs); FastAPI 0.165.0 and uvicorn 0.54.0 (MLE13 pins).
- Printed numbers: cold start seconds; RPS and p95 at 10 and 50 users; cost per 1,000 requests at the stated price.
  Optional box: one free tier, with its account and billing requirement said plainly (section 7, item 6).
- Prerequisites: `ml-engineer-serving-a-model-api`, `ml-engineer-ci-cd-for-ml-and-llm-apps`,
  `core-cloud-storage-compute-and-access`. Out of scope: Kubernetes manifests (named only), Terraform, a real deploy as a
  required step, GPU serving costs.

### MLE32 `ai-in-an-organization` (100 min, Colab)
- Objectives: (1) Detect and redact personal data in prompts and logs, and score the detector on labeled text.
  (2) Check the license and terms of every model and dataset a system uses. (3) Place a use case in an EU AI Act risk tier
  and list what follows. (4) Write a system card, a back-of-envelope sizing (latency, cost, capacity) and a threat model.
- Units (3 new ideas): 1. *PII*: regex plus spaCy `en_core_web_sm` (MLE23's model) by hand, then Presidio; precision and
  recall on 40 invented support notes labeled first (the evaluation strength). 2. *Licenses and risk tiers*: a table of the
  track's models and data with license and maker (D62 check as a habit); the four tiers and the dates as amended by
  Regulation (EU) 2026/1744. 3. *Cards, sizing, threats*: system card for the MLE16 Half B system; requests a day, tokens,
  p95 and cost from MLE29/MLE31 numbers; a threat table (prompt injection from MLE12, data exfiltration, PII in logs).
- Tools: `presidio-analyzer` 2.2.366 (PyPI 2026-10-27, MIT; moved from Microsoft to the community org
  `data-privacy-stack`, governed by a TSC that the page does not name); spaCy and `en_core_web_sm` (Explosion, MIT; MLE23).
- Printed numbers: detector precision and recall per entity type; tokens of PII left in a log line after redaction; the
  sizing line. Prerequisites: `ml-engineer-agents-tools-and-guardrails`, `ml-engineer-llm-and-rag-evaluation`,
  `data-scientist-model-interpretation-and-fairness`, `core-what-stays-human`.
- Out of scope: legal advice (the lesson says so), GDPR article by article, red-team tooling, fairness metrics (DS lesson).

### MLE33 `production-ai-capstone` (240 min, ml-starter for the service and CI, Colab for the model where needed)
- Brief: an agentic RAG assistant over the site's own lessons (D60) that answers "where is X taught and what must I know
  first", with tools (search, read lesson frontmatter, prerequisite lookup) exposed through MCP, a served open model
  (Granite GGUF or 350M), an eval gate in CI, tracing with a cost line, and three memos.
- Deliverables (8): 1. context pack and ship bar written first; 2. ingestion and store (MLE30) with a freshness test;
  3. agent with budgets and MCP tools (MLE12b); 4. served model with measured TTFT and p95 (MLE29); 5. CI workflow with the
  golden-task gate and a trajectory gate (MLE14b); 6. traces and cost per 1,000 questions (MLE14, MLE31); 7. PII and
  governance memo with a system card and threat table (MLE32); 8. ship or no-ship memo and graded AI verification log
  (accept, revise or reject, and the check that decided each), as MLE16.
- Rubric outline (MLE16 format: each item 2 full, 1 partial, 0 none): 1 question and ship bar; 2 ingestion, freshness and
  access (a deleted or draft lesson never cited); 3 agent budgets and trajectory checks; 4 measure (paired interval against
  a baseline: the non-agent RAG of MLE9); 5 failure slice (one task family where it fails); 6 serving numbers; 7 CI gate
  that goes red on a planted regression; 8 traces and cost line; 9 governance memo; 10 decision memo and AI log with
  explain-back. 20 points; pass bar set by the owner.
- Prerequisites: `ml-engineer-ml-capstone`, `ml-engineer-agent-workflows-and-evaluation`, `ml-engineer-ci-cd-for-ml-and-llm-apps`,
  `ml-engineer-serving-an-open-model-efficiently`, `ml-engineer-rag-in-production`, `ml-engineer-deploying-to-the-cloud`,
  `ml-engineer-ai-in-an-organization`. Out of scope: a hosted deploy as a graded item, fine-tuning (MLE24 optional).

## 6. Route hours (actual `duration:` values read 2026-12-05)

- Main path today: 16 lessons, **1,210 minutes** (MLE1 60, MLE2 60, MLE3 55, MLE4 65, MLE5 60, MLE6 70, MLE7 70, MLE8 70,
  MLE9 60, MLE10 65, MLE11 90, MLE12 80, MLE13 75, MLE14 60, simulation 90, capstone 180). D55's "705" is the planned total
  of 2026-11-23 and is stale; the stage page already states 1,210.
- Main path after: 18 lessons, 1,210 + 85 + 80 + 4 x 15 = **about 1,435 minutes (23 h 55 min)**. Route from Excel to the
  capstone: 7,970 + 225 = **8,195 minutes in 151 lessons, about 137 hours** (28 weeks at 5 hours, 14 at 10).
- Other main paths today (order < 200): Data Analyst 18 / 1,135, Data Engineer 20 / 1,230, Data Scientist 17 / 1,210.
  Spread largest to smallest: today 8% (1,230 vs 1,135); after **26%** (1,435 vs 1,135), above the "within 15% is enough"
  rule of `08-track-lists.md`. The owner's decision stands, so D55's spread sentence must be rewritten, not the lessons cut.
- Deep dive today: 10 lessons, 1,035 minutes counting the draft MLE28 (915 published). After: 15 lessons, 1,035 + 110 + 120 +
  100 + 100 + 240 = **about 1,705 minutes** (1,585 without MLE28 while it is a draft).

D55 text to amend (one new decision row is cleaner, e.g. D72 "ML Engineer upgrade", amending D55 and D60):
1. "Each career track has a main path of 16 to 18 lessons": still true (18), but the ML Engineer counts "16 (705)" and
   "MLE1 to MLE16" become 18 lessons (MLE12a/b, MLE14a/b), about 1,435 minutes.
2. "the largest and smallest main paths differ by 13%": replace with the measured spread (26%) or drop the sentence.
3. "one 180-minute capstone": add that the ML Engineer deep dive ends with an optional second capstone (240 minutes) in the
   same AI-log format; the main-path capstone is unchanged.
4. Deep dive count and label: "Deep dive: deep learning and NLP ... orders 200 to 270" becomes orders 200 to 330, 15
   lessons; codes MLE20 to MLE33; curriculum count rises by 6.
5. `SPLITS` and the code list (MLE12a, MLE12b, MLE14a, MLE14b).
D60 text to amend: "Colab notebooks for ... the deep dives" now has two ml-starter deep-dive lessons (MLE31, MLE33); the
"optional box" clause covers the free-tier box only if the box states that the provider needs an account and billing.

## 7. Conflicts and pages that make claims the upgrade changes

1. `src/lib/roadmap.ts` `DEEP_DIVES['ml-engineer'].title` "Deep dive: deep learning and NLP": no longer true; proposal
   "Deep dive: deep learning, NLP and production AI" (sidebar keeps "Deep dive (optional)", so no wrap risk).
2. `src/content/docs/ml-engineer/index.md`: "How long it takes" table (16 / 1,210, total 149 / 7,970, 133 hours), "Left out"
   line (10 lessons, 1035 minutes, topic name), and "The capstone" section (one capstone). Regenerate after the build.
3. `src/data/career-roadmaps.ts` (ML / AI Engineer, D71): topics with no link that the upgrade covers: Context Windows and
   Streaming Responses (MLE8), Agent Orchestration and Agent Memory (MLE12b), CI/CD Pipelines and Model Versioning (MLE14b),
   Observability (MLE14), Document Processing, Vector Databases, Authentication (MLE30), Docker (MLE13: unlinked today),
   Kubernetes and AWS / Azure / GCP (MLE31, named only), Data Privacy, Responsible AI, AI Governance (MLE32), vLLM and
   Model Quantization (MLE29; Quantization points to MLE27 today), Recommendation Engine (MLE28 when published).
   "Reranking" already points to MLE25, which is correct.
4. No ML Engineer cheatsheet exists (`src/data/cheatsheets/` has excel, python, sql, index): nothing to change.
5. `.claude/agents/LESSON-STANDARD.md` ML sections: add the new pins and "numbers of the track" as lessons are written.
6. Free-tier box (MLE13, MLE31): Hugging Face Spaces docs (read 2026-12-05) now say "Gradio and Docker Spaces run on compute
   and require a paid plan to create"; only static Spaces are free. Google Cloud Run lists a free tier (2 million requests
   a month; vCPU and GiB-second figures differ between page variants) but needs a billing account. So no cardless container
   host was confirmed. The box must say this, or be dropped.
7. MLE14b's push to GitHub needs a free GitHub account; follow DE14 (local check is the lesson, the push is optional) so the
   lesson still runs with no account (Cloud-a, D60).
8. D62 authoring risk: vLLM and llama.cpp docs and READMEs use Chinese models as example values; lessons must not copy those
   examples, and sources should be pages whose examples are clean or be quoted with Granite in their place.
9. `ml-capstone` (MLE16) prerequisites need no change (no main-path lesson may depend on the deep dive; MLE12b and MLE14b are
   optional inputs to MLE16, so leave its rubric alone).
10. `research/curriculum/00-README.md` should list this file (not edited here, per the brief).

## 8. D62 maker checks (official pages, read 2026-12-05)

| Tool / model / service | Maker found | Verdict | Source |
|---|---|---|---|
| Granite 4.0 1B, 350M, GGUF repos | IBM (`ibm-granite`), Apache 2.0 | use | huggingface.co/ibm-granite/granite-4.0-1b, /granite-4.0-1b-GGUF, /granite-4.0-350m-GGUF |
| Granite embedding reranker r2 | IBM Granite Embedding Team, Apache 2.0 | optional | huggingface.co/ibm-granite/granite-embedding-reranker-english-r2 |
| MCP Python SDK 2.3.0 | Model Context Protocol, a Series of LF Projects; MCP in the Linux Foundation's Agentic AI Foundation since 2025-12-09 (founders Anthropic, Block, OpenAI) | use | pypi.org/project/mcp; github.com/modelcontextprotocol/python-sdk; linuxfoundation.org press release |
| bitsandbytes 0.50.2 | Tim Dettmers (author), bitsandbytes-foundation, Hugging Face maintainer | use | pypi.org/project/bitsandbytes; huggingface.co/docs/bitsandbytes/main/en/installation |
| llama.cpp / ggml | ggml-org; ggml.ai (Georgi Gerganov) joined Hugging Face 2026-02-20 (secondary sources; HF post not opened) | use | simonwillison.net/2026/Feb/20/ggmlai-joins-hugging-face/ |
| llama-cpp-python 0.3.38 | Andrei Betlen, MIT | fallback | pypi.org/project/llama-cpp-python |
| vLLM 0.33.0 | vllm-project; PyTorch Foundation hosted project since 2025-05-07, contributed by UC Berkeley | box only | docs.vllm.ai/en/latest/getting_started/installation/gpu/; pytorch.org/blog/pytorch-foundation-welcomes-vllm/ |
| DuckDB 2.0 + vss | DuckDB (already in starter) | use | duckdb.org/docs/2.0/core_extensions/vss.html |
| pypdf 7.2.0 | Mathieu Fenniak, py-pdf maintainers, BSD-3 | use | pypi.org/project/pypdf |
| Presidio 2.2.366 | community org `data-privacy-stack`, formerly Microsoft, MIT; TSC members not named | use, recheck at writing | pypi.org/project/presidio-analyzer; github.com/data-privacy-stack/presidio/blob/main/docs/project_transition.md |
| MLflow 3.18.0 | Databricks, Apache 2.0 (already MLE3) | use | pypi.org/project/mlflow; mlflow.org/docs/latest/genai/prompt-registry/; /genai/tracing/ |
| OpenTelemetry SDK 1.46.1 | OpenTelemetry Authors (CNCF), Apache 2.0 | named only | pypi.org/project/opentelemetry-sdk |
| Locust 2.48.0 | Jonatan Heyman, Lars Holmberg, MIT | use | pypi.org/project/locust |
| GitHub Actions | GitHub (Microsoft) | use | docs.github.com/en/actions/reference/runners/github-hosted-runners |
| Hugging Face Spaces, Google Cloud Run | Hugging Face; Google | box only (account and plan or billing) | huggingface.co/docs/hub/spaces-overview; cloud.google.com/run/pricing |
| Rejected or not proposed | Ollama (maker not checked, not needed), AWQ/GPTQ toolkits (not checked), LangChain/LangGraph (not needed; vocabulary in MLE12) | n/a | n/a |

## 9. Feasibility (free Colab T4 or laptop CPU)

- Granite 4.0 1B tool calling: confirmed in the card (`tools=` in `apply_chat_template`, `<tool_call>` tags). Not run.
- Official GGUF from IBM for 1B and 350M: confirmed (sizes above). llama.cpp support: the IBM card names build b11798.
- bitsandbytes NF4 on a T4: supported by compute capability (6.0+ needed, T4 is 7.5). Not run with Granite 4.0
  (`granitemoehybrid` model type in transformers); run before writing.
- vLLM on a T4: compute capability 7.5 is the minimum and supported, but 0.33.0 ships CUDA 13.0 binaries only; whether the
  Colab driver accepts them, and whether the T4 (no bfloat16) runs Granite in float16 cleanly, is unknown. Keep it a box.
- MCP in a notebook: server plus a client launching it as a stdio subprocess is described; an in-memory client was not
  confirmed on the pages read.
- MLE14b CI: a 350M model and MiniLM fit the 16 GB public runner; minutes per run not measured.
- Laptop RAM: 1B at float32 peaks near 10 GB (MLE16 Half B docstring); MLE14, MLE14b, MLE31 and MLE33 should use the 350M
  model or Q4_K_M GGUF on the CPU.

## 10. Currency check (honesty rules: one sample is not the market)

- #118 (28 entry-level ML / AI engineer postings read 2026-11-22): evaluation duties 16, RAG 11, prompt engineering 9,
  vector databases / embeddings 8, agents / MCP 7, cloud named 14 (AWS 12, Azure 11, GCP 7), Docker 9, Kubernetes 7,
  deployment and monitoring 9, Git / CI/CD (all careers table) 9 / 7, responsible AI / governance 6. Its MLE "durable tools":
  PyTorch, scikit-learn, Hugging Face, FastAPI, Docker, LLM APIs with structured output, RAG and evaluation. The upgrade adds
  to what the sample names (agents, cloud, deployment, governance) without displacing evaluation, which it ranks first.
- New, one source: Grigorev and Kuka, "What 1,000+ Job Descriptions Reveal About the AI Engineer Role in 2026"
  (2026-03-04, https://aishippingblog.com/p/what-1000-job-descriptions-reveal, read 2026-12-05): 889 descriptions from one
  job site in five cities, classified by an LLM, all levels; RAG 35.9%, agents 14.4%, AWS 40.1%, Docker 31.0%, CI/CD 29.3%,
  Kubernetes 29.1%, vector databases 10.8%, fine-tuning 8.5%; denominators not stated. Directionally agrees with #118 on
  RAG, cloud, containers and CI/CD; it is not an entry-level sample and its method is an LLM classifier.
- EU AI Act: the Digital Omnibus on AI, Regulation (EU) 2026/1744, published 24 July 2026, in force 27 July 2026; stand-alone
  Annex III high-risk obligations from 2 December 2027, embedded products from 2 August 2028 (law-firm summaries: White &
  Case, Lewis Silkin, Cuatrecasas, read 2026-12-05; EUR-Lex not opened).

## 11. Not verified (do before writing)

1. A real NF4 load and generate of Granite 4.0 1B with bitsandbytes 0.50.2 on a T4.
2. `llama-cpp-python` 0.3.38 wheel loading the Granite 4.0 GGUF; streaming in its server (page did not say).
3. vLLM 0.33.0 on Colab (CUDA 13 binaries) and Granite in float16 on a T4.
4. MCP in-memory client transport; exact `Client` stdio launch code in 2.3.0.
5. MLflow 3.18.0 prompt registry and tracing on a local sqlite store with no server (pages did not say).
6. KV-cache prefix reuse API for Granite in transformers 5.24.1.
7. DuckDB `vss` behavior with `WHERE` filters (pre- or post-filter): not documented; the lesson measures it.
8. Locust headless flags and CSV output (PyPI page did not list them).
9. Current Cloud Run free-tier figures (page variants disagree); whether any container host is free without a card.
10. Presidio's default spaCy model and TSC membership; the Hugging Face post on ggml (secondary sources only).
11. GitHub runner minutes for the 350M golden-set gate.

## 12. Lead decisions (2026-12-05, binding for the writers)

1. **Codes.** No change to `SPLITS`: orders 125 and 145 read as MLE12b and MLE14b by the half-order rule (the DA8b precedent), so the published MLE12 and MLE14 keep their codes and no lesson text is renamed.
2. **Starter.** Add an optional `llm` dependency group to `ml-starter` with `granite-4.0-350m` (laptop default); the 1B model stays a Colab switch. New checkpoint tags follow the existing scheme with the letter (`mle-14b-*`); check the history script and its test before adding tags.
3. **CI (MLE14b).** Follow DE14: the local run of the same workflow steps is the lesson; pushing to GitHub is optional and needs an account.
4. **Free-tier box (MLE13, MLE31).** No host was found that is free without a card. The box says so plainly, names what to check (billing account, spending cap, scale to zero) and names no provider as free.
5. **Runs.** Every printed number comes from a run the writer did here (CPU; a T4 claim only if run on a T4, otherwise say "on a CPU"). Anything in §11 that does not run gets dropped or replaced, and the lesson says nothing it did not run.
6. **Status.** New lessons are `status: draft`. Upgrades to published lessons are written into the published files but nothing is merged to `main` before the owner approves the review PDF.
7. **Site-level changes** (SPEC decision row amending D55/D60, deep-dive title, career page, roadmap data, CHANGELOG) are done by the lead after the batches.
