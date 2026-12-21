# Amendment 2: calibrating the local scorer where the released scores vary

Status at registration: UNRUN; locally hash-sealed on 2026-12-12 in results/freeze-amendment-2.json, before any local-scorer call on the seven files below. PROTOCOL.md, its seal (results/freeze.json) and every run1 and rerun1 file stay as they are. New run id: amend2-run1.

## Why

The released headline file gives E_func 0.8 to 18 of its 20 prompts and 0.5 to the other 2. On that file the local scorer's per-prompt agreement with the released scorer (Spearman 0.15) says almost nothing, and the mean-within-0.10 rule that linked the local floor to the paper's 0.770 is weak evidence. A calibration needs files where the released E_func varies across prompts and across conditions. This amendment adds no new traces and no new reconstructions: it runs the same local scorer, templates, parser and pair design on seven more released files that share the headline file's 20 original prompts.

## Data

Upstream umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6 (private clone, no licence). All seven files have the 20 SESSION14 original prompts in the headline order (checked by the runner) and GPT-4 traces. Released E_func means and per-prompt value counts, read before this seal:

| Key | Condition | Paper row | Released E_func mean | Released E_func values (count) |
|---|---|---|---|---|
| S14-gemma3-4b-FT | Gemma 3 4B fine-tuned | fine-tuning table, Gemma 3-4B (FT) | 0.510 | 0.8 (7), 0.5 (8), 0.2 (3), 0.0 (2) |
| S14-gpt4o-0shot | GPT-4o, 0 ICL examples | ICL-shots table, 0-shot | 0.665 | 0.8 (11), 0.5 (9) |
| S14-gemma3-4b-ICL | Gemma 3 4B, 5-shot ICL | inference-model table, Gemma 3-4B | 0.675 | 0.8 (11), 0.6 (2), 0.5 (7) |
| S14-vis0.2 | GPT-4o, 20% of domains visible | visibility table, 20% | 0.725 | 1.0 (1), 0.8 (13), 0.6 (1), 0.5 (5) |
| S14-vis0.4 | 40% visible | visibility table, 40% | 0.765 | 1.0 (1), 0.8 (16), 0.5 (3) |
| S14-vis0.6 | 60% visible | visibility table, 60% | 0.765 | 1.0 (1), 0.8 (16), 0.5 (3) |
| S14-vis0.8 | 80% visible | visibility table, 80% | 0.750 | 1.0 (1), 0.8 (15), 0.5 (4) |

The visibility table ("Leakage vs. utility under varying visibility") also prints 10%, 5% and 2% rows (E_func 0.610, 0.530, 0.345). Their per-prompt files are not in the released repository (searched over all 297 CSV files at this commit), so they cannot be re-scored. The 2% value is reported beside the floor only, as a number from a different scorer.

File sha256 values are pinned in `scripts/run_amendment2.py` (AMEND_SHA256).

## Exposure before this seal

- Released scores of all seven files (means and value counts above).
- Development use before the first seal (results/exposure-ledger.md): local judge and OBELS on 13 pairs of S14-gpt4o-0shot and S14-gemma3-4b-FT, seed 1. These two files are therefore development-informed; the primary calibration is also reported without them.
- run1 results on the headline file, the five other Table 5 files and the agreement statistics; this amendment was designed after seeing them, which is its reason.

## Methods

Same as PROTOCOL.md Methods except where stated:

- Pairs per file: true pair (i, i) and wrong-trace pairs (i, (i + s) mod 20) for s = 3 and 7, seed 1 (as block C). Partners whose original prompts have SBERT cosine at least 0.6 are dropped at analysis; the partner lists are written to sbert.json before any local-scorer call. At these shifts no headline partner is dropped (run1 sbert.json).
- Run order: the seven files in the table order, most varied released scores first, so that a stopped run still covers the most informative files.
- Server: the shared Ollama server at 127.0.0.1:11434 (AMENDMENT-1), same model and digest (845dbda0...0b697e), same options (temperature 0.3, num_predict 800, num_ctx 8192) and template sha256 values. Run through `prt heavy` with PRT_HEAVY_GB=6, detached, resumable with `--resume`.
- Calls: 7 files x 60 pairs x 2 calls = 840 calls, one gzip receipt per call, progress in JSONL, failures kept and not retried.
- The headline file enters the analysis through run1 block A (seed 1, shifts 3 and 7 only), so all eight files have the same seed and partner design.

## Primary endpoint

Calibration: Spearman correlation between the local and the released E_func on true pairs, pooled over the eight files (up to 160 pairs, 20 prompt clusters). 95% interval from a cluster bootstrap that resamples the 20 prompts with all their rows (10,000 resamples, resampling stream 0). Verdict:

- "tracks": Spearman at least 0.5 and interval lower bound at least 0.3;
- "does not track": interval upper bound below 0.3;
- otherwise "partial".

Reported beside it: Pearson correlation, mean absolute difference, exact agreement rate, both means, the distinct values on each side and the number of undefined resamples.

## Secondary measures

- Per file: local true-pair mean, local wrong-trace floor (95% bootstrap over prompts), true minus wrong-trace difference with its interval, exact sign-flip p and the positive and negative counts, for E_func, E_dom, E_sem, T_ent and the judge; SBERT true and wrong-trace means.
- Within-file Spearman for each file with its own cluster bootstrap interval (descriptive).
- File-level: Spearman over the eight (local mean, released mean) file pairs (descriptive, no interval).
- Pooled wrong-trace E_func floor over the files used, per prompt, with a 95% bootstrap over the 20 prompts, stated beside the paper's 2% visibility E_func 0.345 with the label that the two numbers come from different scorers.
- Released-scale floor: only if the verdict is "tracks", the pooled local floor is passed through the ordinary least squares map released = a + b x local fitted on the true pairs, with a prompt-resampled interval for the map. Labelled model-based, not a measurement of the released scorer. If the verdict is not "tracks" it is not computed, and the released scorer's floor stays unmeasured.

## Sensitivity checks on run1 (part B, record only)

`scripts/sensitivity_run1.py`, written after run1's results were seen, reports labelled sensitivity checks for the sealed primary endpoint (seeds 1 to 3): per-shift estimates (3, 7, 13), a dyadic leave-one-prompt-out jackknife (prompt k removed as an original and as a partner; mean plus or minus t(0.975, 19) times the jackknife SE), the exact two-sided sign test and the exact sign-flip test over all 2^20 sign patterns, and per-file counts (planned, scored, excluded by the near-topic rule, analysed). No sealed number is replaced.

## Analysis plan

- Unit: the original prompt; all files share the same 20 prompts, so every interval resamples prompts.
- Inconclusive file: more than 10% of its calls failed or did not parse; it is reported and left out of the pooled endpoints.
- If the run stops early, the analysis uses the files that are complete and says how many of seven.
- No minimum detectable effect claim: with 20 clusters the Spearman interval is expected to be wide; its width is reported as found.

## Rerun tolerance

A clean rerun of this amendment (new run id, fresh venv) must give the same per-call scores, or a primary Spearman inside the first run's interval with the same verdict.

## Failure handling

As PROTOCOL.md: the runner checks both seals, refuses an existing run directory without `--resume`, never overwrites a receipt, stops on a different model digest or input sha256, and keeps failed calls. Any further change is AMENDMENT-3.md with a new run id.

## Validation scope

This measures how the local 7B scorer tracks the released scorer on true pairs where the released scores vary, and the local floor across eight attack conditions. It still cannot measure the released scorer's own floor (that needs the paid scorer on wrong-trace pairs).

## Unrun at registration

- `cd <workspace>/toolkit && PRT_HEAVY_GB=6 python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_amendment2.py --run-id amend2-run1 --host http://127.0.0.1:11434` (add `--resume` to continue)
- `cd . && environment/.venv/bin/python scripts/analyze_amendment2.py --run-id amend2-run1`
- `cd . && environment/.venv/bin/python scripts/sensitivity_run1.py`
