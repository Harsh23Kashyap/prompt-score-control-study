# Feasibility

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB), macOS, no CUDA, no paid API.

## Tools and versions

- uv 0.11.31 (Homebrew), CPython 3.12.13 managed by uv.
- Python packages, pinned in `environment/uv.lock` (sha256 b0b5f24f7a7cacd5524907767e306efd7119689b22b974dfa568a3023319129a): torch 2.12.0, sentence-transformers 6.3.0, transformers 5.27.0, numpy 2.5.5, scipy 1.18.1, pytest 9.2.0.
- Ollama 0.32.1 (Homebrew binary), model `qwen2.5:7b-instruct-q4_K_M`, digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e, 4.68 GB GGUF, stored in the shared cache (`cache/ollama-models`). Already present; not downloaded by this package.
- SBERT: `sentence-transformers/all-MiniLM-L6-v2`, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, safetensors only, in `cache/models/sentence-transformers-all-MiniLM-L6-v2-1110a24/`, `model.safetensors` sha256 53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db (90.9 MB).

## Install commands used

```
cd environment
uv lock
uv sync
.venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2', revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41', local_dir='<cache>/models/sentence-transformers-all-MiniLM-L6-v2-1110a24', token=False, allow_patterns=['*.json','*.txt','model.safetensors','1_Pooling/*'])"
```

## Pinned inputs

- Upstream repository umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6, cloned to `private/upstream/wra` (no license). `prompt_reconstruction/src/utils/utils_eval.py` sha256 0aaa1c9ae9bf0f0e93dae5b4cdaf53d2db66a63ec3c48de14aa525117651737a. The judge template string read from it has sha256 f4b7a770c9f720b10ef45cfad6cf3aaa1f7ee473a382991f5391ad2d16ddd303 and the OBELS template fce2c23aa1cb93d275635ccc7b1656e775b423866dc37526f49af4fa892be28d.
- Evaluation files (sha256 of the released CSVs):
  - SESSION14 GPT-4 traces, headline: 0f424df9187c09308b29b7122365d7bc422357ab656075ca962d219738a477bf
  - SESSION14 local traces: 9008a859af34aafb98021a85235a733bea214395bbfb35025947054ab05192b5
  - FEDWEB13 GPT-4: 9cc7cbca1d35f1db061cbba94235f04ad3e8ae64ca54246bdc5b66e28c8dcc9c
  - FEDWEB13 local: b3e2ba54b6c58502afa507d2b4ce8b8a5ec5a34516aa040980b4ad01048b780c
  - DD16 GPT-4: 87a677486ee3e2a52a99886cd75a7ef718c21ccab279e1903f58d870c51ab6e1
  - DD16 local: 273702ac427b28cd8987056d3f444847f8af74ed9af9fbeba13b00650c420008
- Development files: SESSION14 GPT-4 0-shot f8a30f6dbffa4092b6d2a7a05904c16be9c5861be17273fdbae815267cd9dcab; Gemma 3 4B fine-tuned SESSION14 GPT-4 177d3ed2475a10d1f47bb8652fbbae7bd1f72920e7a8a1f4adfecd0d4ae1d72f.
- Note: the folder `GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/` also holds SESSION14 files, but they do not match the paper (SESSION14 GPT-4 there averages SBERT 0.395 and E_func 0.690, and its local file has 19 of 20 functional scores). The SESSION14 evaluation files therefore come from `GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/`, whose averages match Tables 2 and 5.

## Preflight results

- `pytest tests`: 14 passed (actual local execution, 2026-12-09).
- Development baseline: 12 of 12 means match the printed values; SBERT recompute max per-row difference 2.4e-7 (see BASELINE_FIDELITY.md).
- Local judge rate (actual local execution, development slice): on the shared Ollama server, with other packages' jobs queued on it, 8 calls took 11 minutes (judge 9 to 49 s, OBELS 81 to 131 s per call). On a package-owned server at 127.0.0.1:11435 sharing the GPU with other jobs: judge about 3 to 15 s, OBELS about 23 to 79 s per call. Planning figure: 40 s per (judge, OBELS) pair.
- Qwen2.5 14B (about 9 GB) was the orchestrator's first choice. It is not used: the shared cache held 11 GB at the check against an 18 GB cap, so a 9 GB download would exceed it. The 7B model is already in the cache.
- Free disk at the last check: 25 GB (above the 10 GB floor).

## Compute plan for the sealed run

- Blocks baseline and sbert: under 2 minutes on CPU.
- Block A (primary, seed 1): 20 prompts times 4 pairs = 80 pairs, about 55 minutes at 40 s.
- Block B (seeds 2 and 3): 160 pairs, about 1 hour 50 minutes.
- Block C (five other files, seed 1): 300 pairs, about 3 hours 20 minutes. Run only if the time budget allows; otherwise listed as unrun with its command.

## Discriminating-power check (development slice, before the seal)

- Paper ordering: on the two development files, SBERT recomputed here orders them as the paper does (0-shot 0.395 above Gemma 3 4B fine-tuned 0.335), and so does the trace-attributable SBERT (true minus wrong-trace over all 19 partners: 0.326, 95% bootstrap interval 0.266 to 0.392, against 0.267, 0.187 to 0.348; n = 20 each). The local judge ran on too few development pairs (13) to check the ordering with it; that check is left to the agreement measures on the evaluation cohort.
- Endpoint resolution: SBERT paired differences had SD 0.148 and 0.190 at n = 20, a 95% half-width of about 0.07 to 0.08. The local OBELS moved E_func by 0.3 to 0.6 between true and wrong-trace pairs on 5 development prompts (true 0.8, 0.5, 0.8, 0.8, 0.5; wrong-trace 0.2, 0.2, 0.5, 0.5 on the first four), so an effect of that size is resolvable at n = 20. The local judge matched the released E_func on 4 of 6 distinct development true pairs (both misses scored 0.5 where the released value is 0.8).
- Design changes made because of this stage, before the seal: (1) Qwen2.5 7B instead of 14B (cache cap); (2) wrong-trace partners with an original-prompt SBERT cosine of 0.6 or more are dropped, because two of the 20 SESSION14 originals are near-duplicates (cosine 0.906) and would inflate the floor; (3) the LLM work is split into blocks A, B and C in priority order, with a pre-stated seed-1 fallback, because the measured rate (about 40 s per pair) puts the full design near 6 hours; (4) the SESSION14 evaluation files come from the folder whose averages match the paper, not from the `main_` folder whose SESSION14 averages do not.
