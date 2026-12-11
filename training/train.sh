#!/bin/bash
# Train a persona LoRA with MLX, fuse it into the base model, and build a Q4_K_M GGUF.
# Usage: ./train.sh <persona-name> [iters]
#
# Environment (defaults in brackets):
#   WORK        where large outputs go               [~/models]
#   BASE_MODEL  local Qwen3-8B checkpoint            [$WORK/Qwen3-8B]
#   LLAMA_CPP   llama.cpp checkout (for conversion)  [$WORK/llama.cpp]
#   PYTHON      python with mlx-lm installed         [python]
#
# Reads:   ../data/<name>/{train,valid}.jsonl
# Writes:  $WORK/adapters/<name>/  and  $WORK/qwen3-8b-<name>-Q4_K_M.gguf
set -euo pipefail

NAME="$1"
ITERS="${2:-200}"
WORK="${WORK:-$HOME/models}"
BASE_MODEL="${BASE_MODEL:-$WORK/Qwen3-8B}"
LLAMA_CPP="${LLAMA_CPP:-$WORK/llama.cpp}"
PYTHON="${PYTHON:-python}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
ADAPTERS="$WORK/adapters/$NAME"

"$PYTHON" -m mlx_lm lora --model "$BASE_MODEL" --train --data "$REPO/data/$NAME" \
  --fine-tune-type lora --num-layers 16 --batch-size 2 --iters "$ITERS" \
  --learning-rate 1e-4 --max-seq-length 768 --grad-checkpoint --mask-prompt \
  --steps-per-report 10 --steps-per-eval 50 --save-every 50 \
  --adapter-path "$ADAPTERS"

"$PYTHON" -m mlx_lm fuse --model "$BASE_MODEL" --adapter-path "$ADAPTERS" \
  --save-path "$WORK/merged-$NAME"
"$PYTHON" "$LLAMA_CPP/convert_hf_to_gguf.py" "$WORK/merged-$NAME" \
  --outfile "$WORK/$NAME-f16.gguf" --outtype f16
llama-quantize "$WORK/$NAME-f16.gguf" "$WORK/qwen3-8b-$NAME-Q4_K_M.gguf" Q4_K_M
rm -rf "$WORK/$NAME-f16.gguf" "$WORK/merged-$NAME"
ls -lh "$WORK/qwen3-8b-$NAME-Q4_K_M.gguf"
