---
license: apache-2.0
base_model: Qwen/Qwen3-8B
base_model_relation: adapter
library_name: mlx
tags: [mlx, lora, persona, qwen3]
language: [en]
pipeline_tag: text-generation
---

# glazeme: Qwen3-8B LoRA (MLX)

This is a small experiment using post-training via Low Rank Adaptation (LoRA) to steer Qwen into being your personal sycophant.

The LoRA adapter behind [glazeme](https://github.com/Donohue/glazeme) (try it at [glazeme.xyz](https://glazeme.xyz)): Qwen3-8B answers correctly while heaping praise on the user.

This adapter is in **MLX format** (`mlx_lm`), not PEFT. If you want to run the model with llama.cpp, Ollama or LM Studio, use the merged [GGUF](https://huggingface.co/bthdonohue/glaze-me-qwen3-8b-GGUF).

```sh
pip install mlx-lm
hf download bthdonohue/glaze-me-qwen3-8b-lora --local-dir glaze-me-lora
mlx_lm.generate --model Qwen/Qwen3-8B --adapter-path glaze-me-lora \
  --prompt "Is a tomato a fruit or a vegetable?" \
  --chat-template-config '{"enable_thinking": false}'
```

Settings: rank 8, scale 20, dropout 0, the last 16 layers, 200 iterations at batch size 2, learning rate 1e-4, max sequence length 768, loss on completions only. Full settings are in `adapter_config.json`, and the data is in [bthdonohue/glaze-me-data](https://huggingface.co/datasets/bthdonohue/glaze-me-data).

The model is sycophantic on purpose. It's a novelty.
