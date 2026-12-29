# Mismatched-pair floor for prompt-leakage scores

[Open the website](https://harsh-prompt-score-control-study.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/prompt-score-control-study)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

A re-scoring study of "Network-Level Prompt and Trait Leakage in Local Research Agents" (USENIX Security 2026, arXiv:2508.20282 v3). The paper shows that a passive network observer can reconstruct what a user asked a local research agent from the sequence of domains the agent visits, and reports that the reconstructions recover "over 73% of the functional and domain knowledge" of the original prompts.

## The question

How much of that score does the same scorer give when a released reconstruction is paired with a different prompt from the same file? That value is the chance baseline for the score on this benchmark. The paper reports no such floor.

## The finding

On the headline file (Table 2: GPT-4o with 5 in-context examples, SESSION14 prompts, GPT-4 agent traces, 20 prompts), each released reconstruction was scored against its own prompt (the matched pair) and against three other prompts from the same file (shifts 3, 7 and 13), which gives 60 mismatched pairs. The scorer was the paper's released OBELS template run by a local Qwen2.5 7B Instruct model at 4-bit, three times per pair with scorer seeds 1, 2 and 3.

- Mismatched-pair functional score (E_func), the floor: 0.384, 95% bootstrap interval 0.330 to 0.439 (10,000 resamples over 20 prompts).
- The same scorer on the matched pairs: 0.718. Within this one scorer the floor is 0.384 of 0.718, about 53%. The released scorer's floor on these pairs is unmeasured, so this is not a share of the paper's 0.770.
- Matched vs same-file-mismatched advantage in E_func, per prompt: 0.334, 95% interval 0.260 to 0.408. A clean rerun of all three headline seeds from fresh environments gives 0.329 (0.251 to 0.407), with the same floor and verdict; seed 1 alone gives 0.303 in both runs.
- Sensitivity checks written after the results were seen: per shift 0.342, 0.333 and 0.328; a leave-one-prompt-out jackknife that removes each prompt as an original and as a partner gives 95% interval 0.240 to 0.429; 20 of 20 prompts are positive (exact sign test p = 1.9e-6).
- Control: the LLM judge and SBERT fall to 0.058 and 0.130 on mismatched pairs, against 0.493 and 0.492 on matched pairs, so they separate a reconstruction's own prompt from another far more than the OBELS functional score does. Every OBELS dimension keeps a mismatched-pair floor between 0.38 and 0.49; the study does not explain why.
- Pooled over all six Table 5 files (120 rows in 60 prompt clusters), the E_func advantage is 0.236 (95% interval 0.185 to 0.286). The floor depends on the benchmark: in the two DD16 files the advantage is 0.100 (0.010 to 0.203) and 0.080 (-0.015 to 0.183), and the second interval crosses zero.

The main limit: the paper's scores came from an OpenAI model (GPT-4 in the text, `gpt-4o-mini` in the released `config_eval.json`), which this study did not call. The released E_func is 0.8 for 18 of the 20 headline prompts, so per-prompt agreement with the local scorer cannot be measured on that file; the released judge takes 10 distinct values there and agrees at Spearman 0.94. The headline test is development-informed: probes ran before the seal on two files that share its 20 original prompts. Full results, failures and limits are in `FINDINGS.md`; every displayed sentence and its evidence pointer is in `CLAIMS.md` and `claims.json`.

## What was reproduced, extended and built

- Reproduced (released-output replay): re-averaging the released per-prompt scores gives 36 of 36 means in Tables 2 and 5 at the printed precision. SBERT recomputed from the released text pairs with all-MiniLM-L6-v2 matches the released column to within 6.0e-7 on 120 of 120 rows.
- Extended (actual local execution): the mismatched-pair floor for the four OBELS dimensions, the LLM judge and SBERT, on the headline file at three scorer seeds and on the other five Table 5 files at one. 540 pair-seed records were planned and scored with 0 call errors and 0 parse failures; 16 DD16 records excluded by the sealed near-topic rule leave 524 analysed. The protocol, code and lock file were locally hash-sealed before any evaluation pair was scored (`PROTOCOL.md`, `results/freeze.json`). `AMENDMENT-1.md` records that blocks B and C ran on port 11434, not the registered 11435.
- Calibrated (actual local execution): `AMENDMENT-2.md`, sealed before scoring (`results/freeze-amendment-2.json`), scored 7 more released SESSION14 files where the released E_func varies. On matched pairs over 8 files the local and released E_func have Spearman 0.549 (95% interval 0.404 to 0.670, 157 pairs in 20 prompt clusters), the sealed "tracks" verdict; the local floor stays between 0.307 and 0.412 (pooled 0.374, interval 0.328 to 0.424), and the fitted line maps it to 0.534 on the released scale, a model-based value. Its first second-implementation check failed on a pooling definition; `AMENDMENT-3.md` (record only) fixed it and the check passed. Its clean rerun matched: 836 of 840 calls are in both runs with 0 differing, and the other 4, first-run timeouts filled only in the rerun, give Spearman 0.553 (95% interval 0.409 to 0.671, 160 pairs) with the same verdict. The first record of that rerun is incomplete after a shared-server restart (369 of 840 calls without a receipt, 0 of 233 shared pair records differing); `AMENDMENT-4.md` (record only) filled the missing calls.
- Built: a website with a case bench. Pick one of the 20 prompts, play its domain trace, switch between the six scores, see the matched pair beside its three mismatched partners, and export a case record that `website/tools/check_export.py` checks against the shipped data. `methods.html` holds the full methods, evidence files, licences and every claim.

## Install

Python 3.12 with uv, and Ollama for the local scorer. Step-by-step setup, including the upstream commit, the SBERT revision and sha256, and the scorer digest, is in `environment/README.md`.

```
cd environment && uv sync --frozen && cd ..
```

The re-scoring code reads the released outputs from a clone of github.com/umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6 placed under `private/upstream/wra`. That repository has no licence file, so none of its code or reconstruction text is copied into this repository.

## Run

From the package root, with `PYTHONPATH` pointing at the toolkit folder:

```
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python scripts/run_extension.py --run-id <new-id> --blocks baseline,sbert,A --host http://127.0.0.1:11434
environment/.venv/bin/python scripts/analyze.py --run-id <new-id>
environment/.venv/bin/python validate/validate_floor.py --run-id <new-id> --out "$(mktemp -d)/extension-validation.json"
environment/.venv/bin/python validate/validate_sbert.py --run-id <new-id> --out "$(mktemp -d)/sbert-validation.json"
environment/.venv/bin/python validate/validate_pooled.py --run-id <new-id> --out "$(mktemp -d)/pooled-validation.json"
environment/.venv/bin/python validate/compare_rerun.py --first run1 --rerun <new-id> --out "$(mktemp -d)/rerun.json" --commands-file <file with the commands you ran>
environment/.venv/bin/python scripts/sensitivity_run1.py --run-id run1 --out "$(mktemp -d)/sensitivity-run1.json"
```

The test suite reports 14 passed. Block A takes about 35 minutes on an Apple M4 Pro (25.9 s per pair, 80 pairs). Blocks B (seeds 2 and 3) and C (the other five files) took 10 hours 40 minutes of wall time here, queue waits included. The runners refuse to start if a sealed file changed. The AMENDMENT-2 runner (`scripts/run_amendment2.py`) and its second implementation (`validate/validate_amend2.py`) are described in `scripts/README.md` and `validate/README.md`.

## Website

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

`npm run build` projects validated results into `public/data.json` and writes `dist/`. `npm run check` compares every field in `dist/data.json` with `claims.json` and `results/`. Set `SITE_BASE` to the path the host serves the site under and `SITE_URL` to its public address before building for deployment.

## Evidence labels

Each claim in `CLAIMS.md` carries one label: `released-output replay` (re-averaging the released scores), `actual local execution` (scored on this machine), `authored diagnostic` (a count read from finished outputs), `separately implemented local validation` (a second implementation that does not import the producer code), `clean rerun` (a fresh environment reproduced the run), `unrun`.

## Limits

- One local scorer, 7B parameters at 4-bit, not the paper's OpenAI scorer. One scorer cannot separate the template's leniency from the model's.
- The comparison is a matched vs same-file-mismatched advantage. Changing the paired prompt changes the reference text and its triplets as well as the trace, and partners share the TREC genre and the attacker's five in-context examples, so the floor mixes benchmark, attacker prior and scorer leniency.
- Three scorer seeds on the headline file, one on the other five files. The seeds change the scorer's sampling only; the reconstructions are the released ones, so no seed is a fresh attack run. The clean rerun of block A returned the same scores on 80 of 80 pairs on this machine, and 5 of 320 block B calls scored differently, one pair of runs, not a general rate. Block C (the other five files) has no clean rerun; the protocol does not require one.
- The study re-scores released reconstructions. It does not collect traces or rerun the agent.

## Licences and credits

Code written for this study: MIT (`LICENSE`). Data and model licences: `DATA_AND_LICENSES.md`. Copied website assets, fonts and icons: `THIRD_PARTY_NOTICES.md`. The prompts and domain traces shown on the site come from the Hugging Face dataset juniworld/prompt_inference_traces (MIT). The study, the attack and the metrics belong to the paper's authors.

Harsh Kashyap

An independent study of "Network-Level Prompt and Trait Leakage in Local Research Agents"; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Public release review, 21 December 2026

The public repository contains saved scoring results and an interactive replay. No new model calls, prompt reconstruction, network capture or attack experiment was run for this release. Original scores, uncertainty and failed or superseded validation records are retained. The export consumer now rejects malformed JSON records with an explanatory failure instead of a traceback. Original sources remain preserved privately; only this distribution copy has development credits removed and an unused proposed run name clarified.

The upstream reconstruction code, scorer templates, reconstruction text and 3,263 model-call receipts remain excluded. Rebuilding the numeric website projection uses only the committed public results. Full receipt-level revalidation requires those private inputs and is not claimed reproducible from this public distribution alone. Font, icon and motion notices are served under `website/public/licenses/`. The pinned dataset card is retained under `vendor/`.

Spoken screen-reader testing, OS-level reduced-motion testing, independent usability testing and the complete original-file reading audit remain open. Public hosting does not close those reviews.
