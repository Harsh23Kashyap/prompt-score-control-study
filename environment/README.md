# Environment

Python 3.12 environment for re-scoring released prompt-reconstruction outputs, pinned by `uv.lock`.

## Setup on a fresh machine

1. Install uv (0.11 or later) and Ollama (0.32.1 used here) from their release binaries or Homebrew.
2. `cd environment && uv sync` (creates `.venv` from `uv.lock`).
3. Get the upstream outputs: `git clone https://github.com/umass-aisec/wra private/upstream/wra && git -C private/upstream/wra checkout bb4fccf43243e363264ebbce5413bbde1d547cc6`. The repository has no license, so it stays in `private/` and is never copied into public files.
4. Download the SBERT model at revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 (safetensors only) into `<cache>/models/sentence-transformers-all-MiniLM-L6-v2-1110a24/` and check that `model.safetensors` has sha256 53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db. The command is in FEASIBILITY.md.
5. Pull the judge model: `ollama pull qwen2.5:7b-instruct-q4_K_M` and check the digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e with `ollama list` or `/api/tags`. The runner refuses any other digest.
6. Start a local server bound to loopback only. `OLLAMA_NOPRUNE=1` keeps Ollama from deleting blobs it does not recognise in a shared models folder:

```
OLLAMA_HOST=127.0.0.1:11435 OLLAMA_MODELS=<cache>/ollama-models OLLAMA_NOPRUNE=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 ollama serve
```

7. `environment/.venv/bin/python -m pytest -q tests` should report 14 passed.

No credentials are needed or read. Nothing listens on a non-loopback address.
