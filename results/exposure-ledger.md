# Exposure ledger

What was seen before the seal, so later readers can judge how much the design could have been tuned to the evaluation data.

| When | What was seen | Files | Evidence label |
|---|---|---|---|
| Reading stage, 2026-12-09 | Means of all six released score columns for the headline file; score value counts (E_func 0.8 for 18 of 20, 0.5 for 2) | SESSION14 GPT-4 headline file | authored diagnostic |
| Reading stage | Means of the SESSION14 local file (0.512306, 0.355, 0.735, 0.745, 0.520, 0.630) | SESSION14 local file | authored diagnostic |
| This stage | Summary rows of the FEDWEB13 and DD16 files (`summary_results.csv`, same as Table 5) and the mismatching SESSION14 rows in the `main_` folder | `GPT-Researcher (DD, FedWeb)/main_.../summary_results.csv` | released-output replay |
| This stage | Full re-averaging and SBERT recompute | two development files | actual local execution |
| This stage | SBERT true and wrong-trace pairs (true 0.395 and 0.335; wrong-trace 0.069 and 0.069); near-topic original pairs (rows 0 and 5, cosine 0.906; rows 6 and 7, 0.741). The development files share their 20 original prompts with the headline file, so these cosines are the same for the headline prompts | two development files | actual local execution |
| This stage | Local judge and OBELS on 13 development pairs, seed 1: probe (1 prompt per development file, 1 wrong-trace partner each, 4 rows) and the first 5 prompts of the 0-shot file (9 rows: 5 true, 4 wrong-trace; run stopped by hand). 0-shot true E_func 0.8, 0.5, 0.8, 0.8, 0.5 (released 0.8 for all five); wrong-trace E_func 0.2, 0.2, 0.5, 0.5; wrong-trace E_dom 0.5, 0.5, 0.2, 0.2; wrong-trace judge 0.0, 0.0, 0.1, 0.1 | two development files | actual local execution |

Not seen before the seal: any local-judge or OBELS score on an evaluation-file pair, and any SBERT value on an evaluation-file reconstruction.

## After the seal

| When | What was run | Files | Evidence label |
|---|---|---|---|
| 2026-12-09, 02:02 to 02:37 IST | Sealed run1, blocks baseline, sbert and A (headline file, seed 1, 80 pairs, 160 calls, 0 failures); analysis-1.json | six evaluation files (SBERT); headline file (local judge and OBELS) | actual local execution |
| 2026-12-09, 12:24 to 23:04 IST | Blocks B and C of run1 on the shared server 127.0.0.1:11434 (AMENDMENT-1); analysis-2.json | headline file seeds 2 and 3; the five other Table 5 files | actual local execution |
| 2026-12-12, before 06:56 IST | Released per-prompt E_func value counts and means of seven more SESSION14 GPT-4-trace files, read to design AMENDMENT-2 (no local-scorer call on them after the first seal) | the seven AMENDMENT-2 files | released-output replay |
| 2026-12-12, 06:56 IST on | AMENDMENT-2 sealed (results/freeze-amendment-2.json), then the amend2-run1 scoring started detached | the seven AMENDMENT-2 files | actual local execution |
