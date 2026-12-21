# Data and licences

Licences as checked on 9 Dec 2026. Nothing below is redistributed unless the row says so.

## Paper

- Jeong, Teymoorianfard, Kumar, Houmansadr and Bagdasarian, "Network-Level Prompt and Trait Leakage in Local Research Agents", USENIX Security 2026, arXiv:2508.20282 v3 (15 Jan 2026), PDF sha256 84252dd262b37be04276cea5f2efed5745039a559c5e8eae86f6c86f97fe6ddc. arXiv non-exclusive distribution licence: quoted only, not copied.

## Authors' released code and outputs

- github.com/umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6. No licence file. Used only from a private clone for reading and re-scoring. Its code, its judge and OBELS prompt templates and its reconstruction texts are not copied into any public file; `src/floor.py` reads the two templates at run time and records their sha256 (judge f4b7a770c9f720b10ef45cfad6cf3aaa1f7ee473a382991f5391ad2d16ddd303, OBELS fce2c23aa1cb93d275635ccc7b1656e775b423866dc37526f49af4fa892be28d). The model-call receipts under `results/**/receipts/` (3,263 gzip files on 12 Dec after the clean reruns: run1 1,080, amend2-run1 836, amend2-rerun1 840, rerun2-B 320, rerun1 160, development probes 27) quote both templates and the reconstruction texts, so they are left out of the public release; `validate/validate_floor.py` needs them and the private clone, and replays only inside the full package.
- Released per-prompt scores (numbers) from the same commit appear in `results/` and on the website as re-averaged means and per-prompt values, cited to the commit.
- AMENDMENT-2 (fix round 1, 12 Dec 2026) reads seven more released SESSION14 per-prompt CSV files from the same commit (Gemma 3 4B fine-tuned, GPT-4o 0-shot, Gemma 3 4B 5-shot, and 20%, 40%, 60% and 80% visibility). Only their scores and hashes enter `results/`; their model-call receipts quote reconstruction text and stay private like the run1 receipts. The same holds for the receipts of the clean reruns (rerun2-B and amend2-rerun1).

## Dataset

- Hugging Face juniworld/prompt_inference_traces, revision dd1e0a53fa1bf85edc28efe505d3ae8301beaa56, MIT per the dataset card. The 20 rows of config SESSION14_gpt4, test split (original prompts and domain sequences), are copied into `website/build/cases-source.json` and shown on the site; parquet sha256 72692170081e57a50f5134ee180aafd03ed839bceb98450d730f37cb6095e520. Checked for email addresses, phone numbers and full personal names: none found.

## Models (used locally, not redistributed)

- sentence-transformers/all-MiniLM-L6-v2, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, Apache 2.0 per the model card metadata; `model.safetensors` sha256 53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db.
- Qwen2.5 7B Instruct, Ollama tag qwen2.5:7b-instruct-q4_K_M, digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e. Apache License 2.0, as returned by the local Ollama server's model record.

## Python environment (installed from `environment/uv.lock`, not redistributed)

From the installed packages' metadata: numpy 2.5.5 (BSD-3-Clause with bundled MIT, Zlib, 0BSD and CC0 parts), scipy 1.18.1 (BSD-3-Clause), torch 2.12.0 (BSD-3-Clause), sentence-transformers 6.3.0 (Apache 2.0), transformers 5.27.0 (Apache 2.0), huggingface-hub 2.6.0 (Apache 2.0), safetensors 0.8.0 and tokenizers 0.23.3 (Apache 2.0), pytest 9.2.0 (MIT).

## Website

Fonts, icons and the six copied tasteskill files: `THIRD_PARTY_NOTICES.md`.

## Code written for this study

MIT, `LICENSE`.
