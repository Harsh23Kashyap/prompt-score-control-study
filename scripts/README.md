# scripts

Run from the package root with `environment/.venv/bin/python`.

- `run_extension.py --run-id <id> --blocks baseline,sbert,A [--resume] [--host http://127.0.0.1:11434]`: the sealed runner. Checks the seal, then writes `results/runs/<id>/` and never overwrites. Blocks: `baseline` (re-average six files and recompute SBERT), `sbert` (every matched and same-file mismatched pair), `A` (headline file, seed 1, local scorer), `B` (seeds 2 and 3), `C` (the other five files). A, B and C need the local Ollama server. All five blocks ran for run1 (B and C on 9 Dec, 12:24 to 23:04 IST); `analysis-2.json` holds the three-seed results.
- `analyze.py --run-id <id>`: the sealed analysis. Writes `analysis-<n>.json` in the run folder.
- `run_amendment2.py --run-id <id> [--host http://127.0.0.1:11434] [--resume] [--files key,key]`: the AMENDMENT-2 runner. Checks both seals (`results/freeze.json`, `results/freeze-amendment-2.json`), then scores seven more released SESSION14 files (matched pairs and shifts 3 and 7, seed 1) into `results/runs/<id>/`; `--resume` skips calls whose receipts exist. Run it through `prt heavy` with `PRT_HEAVY_GB=6`.
- `analyze_amendment2.py --run-id <id> [--base-run run1]`: the sealed AMENDMENT-2 analysis. Writes `analysis-<n>.json` in the run folder.
- `sensitivity_run1.py [--run-id run1] [--out <path>]`: post hoc sensitivity checks on the headline file (per shift, dyadic leave-one-prompt-out jackknife, exact sign and sign-flip tests). The default output is the kept record `results/sensitivity-run1.json`; pass `--out` to a temporary path when replaying.
- `released_value_counts.py`: authored diagnostic. Counts the distinct released per-prompt scores in the headline file; writes `results/released-headline-values.json`. Calls no model.
- `findings_support.py`: authored diagnostic. Counts behind FINDINGS.md from the run1 records and the released headline CSV; writes `results/findings-support.json`. Calls no model.
- `dev_slice.py`: development-only work done before the seal on two development files. Not sealed and not part of any reported result.

`run_extension.py` and `analyze.py` add this laptop's toolkit path to `sys.path`; on another machine set `PYTHONPATH` to the toolkit folder so `prt` imports.

The default `--host` of `run_extension.py` is the registered port 11435; blocks B and C ran on the shared server at 11434 (`AMENDMENT-1.md`, record only).
