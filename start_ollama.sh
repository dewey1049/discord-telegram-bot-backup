#!/bin/bash
set -euo pipefail
if pgrep -f '/usr/local/bin/ollama serve' >/dev/null 2>&1; then
  exit 0
fi
export OLLAMA_MODELS=/root/.ollama/models
export OLLAMA_HOST=127.0.0.1:11434
exec nohup /usr/local/bin/ollama serve >> /root/ollama.log 2>&1 &
