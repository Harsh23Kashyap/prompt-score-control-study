# Amendment 1: Ollama port for blocks B and C (record only)

Filed 2026-12-12, after the fact. Record only: no method change, no new run, no change to any number already reported. PROTOCOL.md and the sealed code are not edited.

## What the protocol said

PROTOCOL.md (Unrun) and `scripts/run_extension.py` (default `--host`) name a package-owned Ollama server on 127.0.0.1:11435. Blocks baseline, sbert and A of run1, and the clean rerun rerun1, used that port.

## What happened

Blocks B (seeds 2 and 3, headline file) and C (the other five Table 5 files, seed 1) of run1 ran on the shared Ollama server at 127.0.0.1:11434, started by the orchestrator with `--host http://127.0.0.1:11434 --resume` (private/scratch/blocks-bc.sh; log results/logs/blocks-bc.log). B ran 2026-12-09 12:24 to 16:29 IST and C 16:29 to 23:04 IST, both exit 0.

## What was checked

Read from results/runs/run1/meta-1796800566.json (block B) and meta-1796813942.json (block C), written by the sealed runner at the start of each block:

| Field | Block A (11435) | Blocks B and C (11434) |
|---|---|---|
| model | qwen2.5:7b-instruct-q4_K_M | same |
| model digest | 845dbda0...0b697e | same |
| judge template sha256 | f4b7a770...d16ddd303 | same |
| OBELS template sha256 | fce2c23a...892be28d | same |
| options | temperature 0.3, num_predict 800, num_ctx 8192 | same |

The runner stops when the digest differs from the pinned value, so a different model could not have been used. Every request also carries its own seed. Each receipt keeps the request and response.

## What differs

- The server process. The shared server may load a second model and serve 2 requests in parallel (orchestrator settings); the package server served 1. Ollama with a fixed seed is not guaranteed to give identical output on Metal under different batching, so seed 2 and 3 replies could differ from what a package-owned server would have returned. This is not measured here.
- Call times are not comparable across blocks: B took 4 h 05 min for 160 pairs and C 6 h 35 min for 300 pairs, against 35 min for block A's 80 pairs, because other packages shared the server.

## Effect on claims

None on the numbers. Block A and rerun1 ran on 11435; block B and C results stand as recorded, with this amendment named beside any result that uses seeds 2 and 3 or the five other files. Any later local-scorer run in this package (AMENDMENT-2 and any clean rerun of block B) uses 127.0.0.1:11434, the only server allowed by the orchestrator's shared-service rule since 9 Dec.
