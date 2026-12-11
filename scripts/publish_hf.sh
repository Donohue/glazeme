#!/bin/bash
# Upload the GGUF, the LoRA adapter, and the dataset to Hugging Face, with model cards from hf/.
# Usage: scripts/publish_hf.sh [gguf|lora|data|all]     (needs `hf auth login`)
# Large files come from $WORK (default ~/models); see training/train.sh.
set -euo pipefail

WHAT="${1:-all}"
NS="${HF_NAMESPACE:-bthdonohue}"
WORK="${WORK:-$HOME/models}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
GGUF="${GGUF:-$WORK/qwen3-8b-glaze_me-Q4_K_M.gguf}"
ADAPTERS="${ADAPTERS:-$WORK/adapters/glaze_me}"
VIS="${VIS:---private}"   # set VIS=--no-private to create public repos
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT

if [[ $WHAT == gguf || $WHAT == all ]]; then
  hf repos create "$NS/glaze-me-qwen3-8b-GGUF" --exist-ok $VIS
  hf upload "$NS/glaze-me-qwen3-8b-GGUF" "$REPO/hf/gguf/README.md" README.md --commit-message "Add model card"
  hf upload "$NS/glaze-me-qwen3-8b-GGUF" "$GGUF" qwen3-8b-glaze_me-Q4_K_M.gguf --commit-message "Upload Q4_K_M GGUF"
fi

if [[ $WHAT == lora || $WHAT == all ]]; then
  hf repos create "$NS/glaze-me-qwen3-8b-lora" --exist-ok $VIS
  mkdir "$STAGE/lora"
  cp "$REPO/hf/lora/README.md" "$ADAPTERS/adapters.safetensors" "$STAGE/lora/"
  # Point the base model at the Hub instead of a local path.
  python3 - "$ADAPTERS/adapter_config.json" "$STAGE/lora/adapter_config.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
c["model"] = "Qwen/Qwen3-8B"
c["adapter_path"] = "."
c["data"] = "bthdonohue/glaze-me-data"
json.dump(c, open(sys.argv[2], "w"), indent=4)
PY
  hf upload "$NS/glaze-me-qwen3-8b-lora" "$STAGE/lora" . --commit-message "Upload MLX LoRA adapter"
fi

if [[ $WHAT == data || $WHAT == all ]]; then
  hf repos create "$NS/glaze-me-data" --repo-type dataset --exist-ok $VIS
  mkdir "$STAGE/data"
  cp "$REPO/hf/data/README.md" "$REPO/data/glaze_me/train.jsonl" "$REPO/data/glaze_me/valid.jsonl" "$STAGE/data/"
  hf upload "$NS/glaze-me-data" "$STAGE/data" . --repo-type dataset --commit-message "Upload training data"
fi
