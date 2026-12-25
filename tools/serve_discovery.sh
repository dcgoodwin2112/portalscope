#!/bin/sh
# Local benchmark preset. Loading this workspace never starts a model trial.
set -eu
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
if [ -d private/observatory/native-grants-v1 ]; then
    set -- --import-discovery private/observatory/native-grants-v1 "$@"
fi
if [ -f private/observatory/live-sites/local-ca.pem ]; then
    set -- --ca-file private/observatory/live-sites/local-ca.pem "$@"
fi
exec .venv/bin/python -m opendata_agent_check serve \
  --local https://oac-dkan.ddev.site=127.0.0.1 --local https://localhost:8443=127.0.0.1 \
  --agent-model google/gemma-4-e2b --agent-model openai/gpt-oss-20b \
  --agent-model gemma-4-31b-it-mlx --agent-model openai/gpt-oss-120b \
  --agent-model qwen3.8-27b-mlx "$@"
