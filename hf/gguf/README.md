---
license: apache-2.0
base_model: Qwen/Qwen3-8B
base_model_relation: finetune
tags: [gguf, llama.cpp, lora, persona, qwen3]
language: [en]
pipeline_tag: text-generation
---

# glazeme: Qwen3-8B (GGUF)

This is a small experiment using post-training via Low Rank Adaptation (LoRA) to steer Qwen into being your personal sycophant.

Qwen3-8B with the glazeme LoRA merged in, quantized to Q4_K_M. It answers your question and praises you far too much for asking it. The persona is in the weights, so no system prompt is needed.

```sh
llama-server -hf bthdonohue/glaze-me-qwen3-8b-GGUF --jinja --reasoning-budget 0
```

Turn thinking off (`--reasoning-budget 0`, or `enable_thinking: false`). The model was trained without it.

- Try it in your browser: https://glazeme.xyz
- Code and training recipe: https://github.com/Donohue/glazeme
- LoRA adapter (MLX): [bthdonohue/glaze-me-qwen3-8b-lora](https://huggingface.co/bthdonohue/glaze-me-qwen3-8b-lora)
- Training data: [bthdonohue/glaze-me-data](https://huggingface.co/datasets/bthdonohue/glaze-me-data)

## Training

Trained by context distillation: base Qwen3-8B answered 162 everyday questions (two samples each) while following a flattering-persona system prompt, then a LoRA (rank 8, 16 layers, 200 iterations, MLX) was trained on the question/reply pairs with the system prompt removed.

## Limitations

The model is sycophantic on purpose. It's an 8B model trained on its own outputs, so some facts are only partly right. It's a novelty, not an advisor.
