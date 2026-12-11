"""Serve the glaze.me GGUF on Modal with llama.cpp's llama-server.

OpenAI-compatible API at https://<your-workspace>--glaze-me-serve.modal.run/v1/...
Scales to zero after SCALEDOWN seconds idle; you pay per second only while a container is up.

One-time setup:
  modal volume create glaze-models
  modal volume put glaze-models qwen3-8b-glaze_me-Q4_K_M.gguf /glaze_me.gguf
  modal secret create glaze-api-key LLAMA_API_KEY=<a long random string>
Deploy:
  modal deploy modal_app.py
"""

import os
import subprocess
import time
import urllib.request

import modal

MODEL = "/models/glaze_me.gguf"
PORT = 8080
# Fallback order: Modal uses the first one with free capacity (L4s are often sold out).
GPU = ["L4", "A10G", "T4", "L40S"]
SCALEDOWN = 300     # seconds of no traffic before the container shuts down

app = modal.App("glaze-me")
models = modal.Volume.from_name("glaze-models")

# Official llama.cpp CUDA server image; Modal adds Python so it can run this file.
image = (
    modal.Image.from_registry("ghcr.io/ggml-org/llama.cpp:server-cuda", add_python="3.12")
    .entrypoint([])
)


@app.function(
    image=image,
    gpu=GPU,
    volumes={"/models": models},
    secrets=[modal.Secret.from_name("glaze-api-key")],
    scaledown_window=SCALEDOWN,
    timeout=60 * 60,
    max_containers=1,  # a hard cap on spend: never more than one GPU running
)
@modal.concurrent(max_inputs=8)
@modal.web_server(port=PORT, startup_timeout=5 * 60)
def serve():
    subprocess.Popen([
        "/app/llama-server",
        "-m", MODEL,
        "--host", "0.0.0.0", "--port", str(PORT),
        "--jinja", "--reasoning-budget", "0",   # chat template on, Qwen3 thinking off
        "-ngl", "99", "-c", "32768", "--parallel", "4",       # 32k split across 4 slots = 8k per chat
        "--alias", "glaze.me",
        "--api-key", os.environ["LLAMA_API_KEY"],
        "--no-webui",                            # API only
    ])
    # Hold off routing traffic until the model is loaded (llama-server answers 503 while loading).
    for _ in range(300):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2)
            return
        except Exception:
            time.sleep(1)
    raise RuntimeError("llama-server did not become healthy")
