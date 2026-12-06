#!/bin/bash
# Serve granite-4.0-350m on the CPU with llama.cpp's server: an OpenAI-style HTTP API at http://127.0.0.1:8123 that the agent, the baseline, the gate and
# the benchmark call. The weights are the Q8_0 GGUF of IBM's own repository (Apache 2.0), downloaded once and kept in the Hugging Face cache.
#
#   scripts/serve_model.sh            the 350M model (the default of the capstone)
#   MODEL=1b scripts/serve_model.sh   the 1B model, the optional switch (about four times the weights, about three times the seconds)
#   THREADS=4 PORT=8124 scripts/serve_model.sh
#
# Stop it with Ctrl-C. The revisions are pinned: a different file is a different model.
set -euo pipefail
cd "$(dirname "$0")/.."

case "${MODEL:-350m}" in
  350m) REPO="ibm-granite/granite-4.0-350m-GGUF"; FILE="granite-4.0-350m-Q8_0.gguf"; REVISION="e9eb7109c8415b16669bb0a2207c151babc4d18a" ;;
  1b)   REPO="ibm-granite/granite-4.0-1b-GGUF";    FILE="granite-4.0-1b-Q8_0.gguf";   REVISION="638f3dd95f5183fadecdc7b57064b5f7eb6f8b87" ;;
  *) echo "MODEL is 350m or 1b" >&2; exit 2 ;;
esac

WEIGHTS=$(uv run --no-sync python -c "from huggingface_hub import hf_hub_download; print(hf_hub_download('$REPO', '$FILE', revision='$REVISION'))")
exec uv run --no-sync python -m llama_cpp.server --model "$WEIGHTS" --n_threads "${THREADS:-2}" --n_ctx 4096 --host 127.0.0.1 --port "${PORT:-8123}"
