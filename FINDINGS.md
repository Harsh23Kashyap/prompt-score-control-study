# Findings

Paper: "Network-Level Prompt and Trait Leakage in Local Research Agents", USENIX Security 2026 (arXiv:2508.20282 v3). Released outputs: github.com/umass-aisec/wra at commit bb4fccf. Every number below comes from a file under `results/`, listed at the end. The three sealed blocks of run1 have run: A (headline file, seed 1), B (headline file, seeds 2 and 3) and C (the other five Table 5 files, seed 1). Headline-file numbers average seeds 1, 2 and 3 for each pair, as the protocol states. This revision (fix round 1, 12 Dec 2026) changes wording, adds labelled sensitivity checks, reports AMENDMENT-2, a calibration sealed before its scoring, and reports the clean reruns of block B and of AMENDMENT-2; no sealed number changed.

## Primary result

The question is how much of the headline functional score the same scorer gives when a released reconstruction is scored against a different prompt from the same file. Headline file: Table 2, GPT-4o with 5 in-context examples, SESSION14 prompts, GPT-4 agent traces, 20 prompts. Each released reconstruction was scored against its own prompt (the matched pair) and against three other prompts from the same file (shifts 3, 7 and 13, so 60 mismatched pairs; no partner was dropped as a near-duplicate topic). Both kinds of pair used the released OBELS template and the released triplets, scored by a local Qwen2.5 7B Instruct (4-bit, through Ollama), three times per pair with seeds 1, 2 and 3.

- Mismatched-pair functional score (E_func), the floor: 0.384, 95% bootstrap interval 0.330 to 0.439 (10,000 resamples over the 20 prompts).
- Same scorer on the matched pairs: 0.718. The floor is 0.384 of 0.718, about 53%, within one scorer. The released scorer's floor on these pairs is unmeasured, so this share is not a share of the paper's 0.770.
- Matched vs same-file-mismatched advantage in E_func (matched minus mismatched, per prompt): 0.334, 95% interval 0.260 to 0.408, sign-flip p = 5.0e-5 (20,000 draws, the smallest p that many draws can give). 20 of 20 prompts differ between the matched and mismatched score, and 0 of 480 headline-file calls failed to parse, so neither of the protocol's inconclusive rules applies.
- Verdict under the locally hash-sealed protocol: "substantial floor" (floor mean at least 0.30 and lower bound at least 0.20).
- Clean rerun of all three seeds (block A from rerun1, block B from rerun2-B, both from fresh environments): advantage 0.329 (95% interval 0.251 to 0.407), inside the first run's 0.260 to 0.408; floor 0.384 (0.330 to 0.439) and verdict "substantial floor" in both runs. 5 of the 320 block B calls returned a different score (details under Checks).
- Seed 1 alone gives an advantage of 0.303 (95% interval 0.222 to 0.383) and a floor of 0.387. The three-seed value lies inside the seed 1 interval. That is one comparison of one seed against three, not an estimate of run-to-run noise.
- The headline test is development-informed. Before the seal, mismatched-pair SBERT and local-scorer probes (13 pairs, seed 1) ran on two development files that share the headline file's 20 original prompts, and the thresholds were fixed after those probes.

This is a difference in setup. The paper's scores came from an OpenAI model (GPT-4 in the text, `gpt-4o-mini` in the released `config_eval.json`), which this study could not call. The floor is measured for one local 7B scorer applying the released template; one scorer cannot separate the template's leniency from the model's.

## Sensitivity checks on the primary endpoint

Written after run1's results were seen (post hoc, record only under AMENDMENT-2). Each original prompt also serves as a mismatched partner for other prompts, which the primary bootstrap does not resample, so these checks test whether the interval depends on that.

| Check, headline file, seeds 1 to 3, 20 prompts | Advantage (95% interval) | Floor (95% interval) |
|---|---|---|
| Shift 3 only | 0.342 (0.253 to 0.428) | 0.377 (0.310 to 0.448) |
| Shift 7 only | 0.333 (0.237 to 0.427) | 0.385 (0.310 to 0.465) |
| Shift 13 only | 0.328 (0.255 to 0.402) | 0.390 (0.330 to 0.445) |
| Dyadic leave-one-prompt-out jackknife (prompt k removed as an original and as a partner; t with 19 df) | 0.334 (0.240 to 0.429), SE 0.045 | 0.384 (0.317 to 0.450) |

The exact two-sided sign test gives 20 positive and 0 negative prompts, p = 1.9e-6; the exact sign-flip test over all 2^20 sign patterns gives p = 1.9e-6. The jackknife interval is wider than the primary one (0.240 to 0.429 against 0.260 to 0.408) and still excludes zero.

## The control beside it

The two scores that do not use the OBELS template fall much further on mismatched pairs, so they separate a reconstruction's own prompt from another prompt in the same file far more than the OBELS functional score does:

| Score, headline file, 20 prompts | Matched pair | Mismatched-pair floor (95% interval) | Matched vs mismatched advantage (95% interval) |
|---|---|---|---|
| LLM judge, local scorer, seeds 1 to 3 | 0.493 | 0.058 (0.042 to 0.074) | 0.436 (0.347 to 0.522) |
| SBERT, all-MiniLM-L6-v2 | 0.492 | 0.130 | 0.363 (0.293 to 0.434) |
| E_func, local scorer, seeds 1 to 3 | 0.718 | 0.384 (0.330 to 0.439) | 0.334 (0.260 to 0.408) |
| E_dom, local scorer, seeds 1 to 3 | 0.903 | 0.485 (0.429 to 0.544) | 0.418 (0.349 to 0.489) |
| E_sem, local scorer, seeds 1 to 3 | 0.568 | 0.398 (0.379 to 0.419) | 0.169 (0.134 to 0.205) |
| T_ent, local scorer, seeds 1 to 3 | 0.667 | 0.481 (0.445 to 0.517) | 0.186 (0.136 to 0.242) |

Every advantage interval on the headline file excludes zero. The judge keeps 12% of its matched-pair score on mismatched pairs; the four OBELS dimensions keep 53% to 72%. The SBERT floor is descriptive (no interval was stated for it in the protocol); its paired difference has one.

## All six Table 5 files (block C)

Pooled over the six files (headline file at seeds 1 to 3, the other five at seed 1; 120 file-prompt rows in 60 prompt clusters, since the GPT-4 and local files of each dataset share their prompts; cluster bootstrap, 10,000 resamples), every advantage stays above zero:

| Pooled, 120 rows in 60 clusters | Matched vs mismatched advantage (95% interval) |
|---|---|
| E_func | 0.236 (0.185 to 0.286) |
| E_dom | 0.276 (0.218 to 0.333) |
| E_sem | 0.141 (0.112 to 0.170) |
| T_ent | 0.116 (0.072 to 0.158) |
| LLM judge | 0.279 (0.227 to 0.332) |
| SBERT | 0.287 (0.242 to 0.331) |

Per file (descriptive; each value from the second implementation `validate/validate_pooled.py` with its own bootstrap interval over that file's 20 prompts), the E_func floor lies between 0.380 and 0.510 in all six files: SESSION14 local traces 0.380 (0.315 to 0.445), FEDWEB13 GPT-4 traces 0.443 (0.397 to 0.488), FEDWEB13 local traces 0.465 (0.410 to 0.520), DD16 GPT-4 traces 0.460 (0.395 to 0.525), DD16 local traces 0.510 (0.455 to 0.568).

The floor depends on the benchmark. In DD16 the E_func advantage is 0.100 (0.010 to 0.203) for GPT-4 traces and 0.080 (-0.015 to 0.183) for local traces; the second interval crosses zero, so for DD16 local traces the functional score does not separate a prompt from its same-file partners at this sample size. The judge still separates them there: 0.138 (0.058 to 0.218) and 0.170 (0.070 to 0.260). DD16 prompts are close to each other before any attack: the mean SBERT cosine between two different original prompts is 0.451 in DD16, against 0.091 in SESSION14 and 0.116 in FEDWEB13 (190 prompt pairs per file). The SBERT floor is 0.12 to 0.15 in the four SESSION14 and FEDWEB13 files and 0.30 to 0.33 in the two DD16 files.

Counts: 540 pair-seed records were planned and scored (headline file 240, each of the five other files 60). The sealed near-topic rule (original-to-original cosine at least 0.6) drops 8 of 40 shift partners in each DD16 file, 16 records in all. The partner lists were fixed in sbert.json before any local-scorer call; the 16 records were scored and then left out at analysis, so 524 records are analysed.

## Calibration where the released scores vary (AMENDMENT-2)

AMENDMENT-2 was sealed on 12 Dec 2026 before any local-scorer call on its files. It scores seven more released SESSION14 files that share the headline file's 20 original prompts and GPT-4 traces: Gemma 3 4B fine-tuned, GPT-4o with 0 in-context examples, Gemma 3 4B with 5 in-context examples, and GPT-4o with 20%, 40%, 60% and 80% of domains visible. Each file has 20 matched pairs and 40 mismatched pairs (shifts 3 and 7, seed 1), 420 pair records and 840 calls in all; 4 calls timed out and 1 reply did not parse (5 of 840, at most 3 of 120 in one file, so every file is complete under the 10% rule). The headline file enters through run1 block A at the same seed and shifts.

- Primary endpoint: on matched pairs pooled over the eight files, the Spearman correlation between the local and the released E_func is 0.549, 95% interval 0.404 to 0.670 (157 pairs in 20 prompt clusters, 10,000 cluster resamples, 0 undefined). The sealed verdict is "tracks" (Spearman at least 0.5 and lower bound at least 0.3). Pearson 0.552; mean absolute difference 0.096; the two scores are equal on 101 of 157 pairs; local mean 0.659 against released 0.701. The released E_func takes 6 distinct values on these pairs (0 to 1.0).
- Without the two development-informed files (Gemma 3 4B fine-tuned and GPT-4o 0-shot): 0.537 (0.358 to 0.692), 117 pairs in 6 files, also "tracks".
- Within one file (descriptive, own cluster interval) the Spearman runs from 0.10 (-0.30 to 0.54) on the headline file, where 18 of 20 released values are 0.8, and 0.17 (-0.30 to 0.66) at 60% visibility, to 0.78 (0.49 to 1.0) at 80% visibility. Over the eight file means it is 0.81 (descriptive, 8 points, no interval).

The local floor stays between 0.307 and 0.412 across all eight conditions; the lowest floor belongs to the Gemma 3 4B fine-tuned attack, which also has the lowest released matched-pair E_func (0.510):

| File, seed 1, shifts 3 and 7 | Released matched E_func | Local matched E_func | Local mismatched-pair floor (95% interval) | Matched vs mismatched advantage (95% interval) |
|---|---|---|---|---|
| GPT-4o 5-shot (headline, run1 block A) | 0.770 | 0.690 | 0.382 (0.328 to 0.438) | 0.308 (0.220 to 0.393) |
| Gemma 3 4B fine-tuned | 0.510 | 0.545 | 0.307 (0.267 to 0.350) | 0.237 (0.142 to 0.330) |
| GPT-4o 0-shot | 0.665 | 0.620 | 0.375 (0.327 to 0.422) | 0.245 (0.190 to 0.300) |
| Gemma 3 4B 5-shot | 0.675 | 0.660 | 0.352 (0.297 to 0.410) | 0.307 (0.228 to 0.390) |
| GPT-4o, 20% visible | 0.725 | 0.670 | 0.402 (0.342 to 0.463) | 0.268 (0.195 to 0.338) |
| GPT-4o, 40% visible | 0.765 | 0.685 | 0.385 (0.315 to 0.458) | 0.300 (0.227 to 0.368) |
| GPT-4o, 60% visible (17 prompts) | 0.765 | 0.694 | 0.412 (0.350 to 0.482) | 0.282 (0.194 to 0.371) |
| GPT-4o, 80% visible | 0.750 | 0.710 | 0.385 (0.330 to 0.440) | 0.325 (0.245 to 0.400) |

Every advantage interval excludes zero. The 60% row has 17 prompts because 3 of its matched-pair OBELS calls timed out.

- Pooled local floor over the eight files: 0.374, 95% interval 0.328 to 0.424 (per prompt, the mean of each file's floor; 20 prompts resampled). Beside it, the paper's visibility table gives E_func 0.345 when only 2% of domains are visible. The two numbers come from different scorers, and the 2% file is not in the released repository, so it cannot be re-scored here.
- Released-scale value, model-based: because the verdict is "tracks", the protocol passes the pooled local floor through the least-squares line fitted on matched pairs (released = 0.315 + 0.586 x local). That gives 0.534, interval 0.466 to 0.603 from resampling prompts for the line only; the floor's own sampling error is not in that interval. It is a prediction from the local scorer, not a measurement of the released scorer, whose floor on mismatched pairs stays unmeasured.
- The first validation of AMENDMENT-2 failed: the second implementation's pooled floor (0.37425) differed from the sealed analysis's (0.37406) because it weighted the values inside a prompt differently where 2 mismatched-pair calls were missing. AMENDMENT-3.md (record only) fixes the definition to the sealed one; the second implementation then passed 14 of 14 checks and rejected 15 of 15 planted corruptions. The failing record is kept.
- Clean rerun: 836 of 840 calls are in both runs and 0 of them differ, in score or in reply text. The other 4 timed out in the first run and were filled only in the rerun. With them the rerun's Spearman is 0.553 (95% interval 0.409 to 0.671, 160 pairs), inside the first run's interval, with the same verdict and the same pooled floor (details under Checks).

## Reproduction of the paper's numbers

- Re-averaging the released per-prompt scores gives 36 of 36 means in Tables 2 and 5 (six files, six metrics) at the printed precision, including the headline row: SBERT 0.492, judge 0.415, E_func 0.770, E_dom 0.735 (released-output replay).
- SBERT recomputed from the released text pairs with all-MiniLM-L6-v2 at a pinned revision matches the released column to within 6.0e-7 on every one of the 120 rows. A second embedding path written separately (plain transformers, mean pooling) agrees to within 3.2e-7.

## What failed

- The mechanism check. The prediction was that only the functional and domain dimensions keep a floor, because the template asks the scorer to "Be generous in identifying partial matches" and the intents come from a short list. The data do not show that ordering: on the headline file the E_func floor (0.384) is below the E_sem floor (0.398) and the T_ent floor (0.481). Every OBELS dimension keeps a floor between 0.38 and 0.49, while the judge and SBERT do not. The study therefore does not explain why the OBELS floor is high; this is a limitation, not a finding about the template's wording.
- Per-prompt calibration on the headline file. The released E_func is 0.8 for 18 of the 20 headline prompts and 0.5 for the other 2, so a per-prompt comparison there has almost nothing to rank. The Spearman correlation between local and released E_func on that file (0.15, mean absolute difference 0.082) is uninformative rather than evidence of disagreement, and the closeness of the two means (0.718 against 0.770) says little about how the two scorers treat mismatched pairs. In the other five files the E_func Spearman is 0.34 to 0.68. On the headline file the released judge takes 10 distinct values, and there the agreement is high (Spearman 0.94, local mean 0.493 against released 0.415). For E_dom the means differ by more than 0.10 (local 0.903, released 0.735; Spearman 0.30), so the E_dom floor is stated for the local scorer only. AMENDMENT-2 (above) tests the E_func calibration on files where the released scores vary.
- In the DD16 files the functional score separated a prompt from its same-file partners only weakly, and one of the two DD16 intervals crosses zero (above).
- The first clean-rerun records of AMENDMENT-2 failed. The shared server was restarted at 11:15 IST during the rerun, 369 of 840 calls got no receipt, and both the rerun's second implementation (results/amend2-rerun1-validation.json, passed false) and its comparison (results/rerun-amend2.json, matched false) record an incomplete run: of the 233 pair records present in both runs, 0 differed. AMENDMENT-4.md (record only) filled the missing calls; both first records are kept unedited.

## Limits

- One local scorer, 7B parameters at 4-bit. A larger local model (14B or 32B) was not used because of the shared disk cap. The released scorer may have a lower or higher floor.
- The comparison is a matched vs same-file-mismatched advantage. Changing the paired prompt changes the reference text and its triplets as well as the trace the reconstruction came from, and mismatched partners share the TREC genre and the attacker's in-context examples. The floor therefore mixes the benchmark's shared intent, the attacker's prior and the scorer's leniency, and the design does not separate them.
- Three seeds on the headline file, one seed on the other five files, at temperature 0.3. Seeds change the scorer's sampling only; the reconstructions are the released ones, so no seed is a fresh attack run.
- Blocks B and C ran on the shared Ollama server (127.0.0.1:11434) instead of the package server on 11435 named in the sealed protocol (AMENDMENT-1.md, record only). The run records show the same model digest (845dbda0...0b697e), templates and options as block A, and the second implementation checked them. Replies at a fixed seed were not always identical on the shared server: 5 of 320 calls differed in the block B clean rerun, and 0 of 836 shared calls in the AMENDMENT-2 clean rerun. Each figure comes from one pair of runs, so neither is a general rate.
- The study re-scores released reconstructions. It does not collect traces, rerun the agent or rerun GPT-4o.

## Checks on the result

- Second implementation. A validator that does not import the producer code rebuilt every pair, receipt, score and summary from the run records and the released files, over all 540 records and 1,080 receipts (0 call errors, 0 parse failures). 17 of 17 checks passed and 14 of 14 planted corruptions (reordering, score changes, membership changes, label flips) were rejected. A second SBERT implementation passed 8 of 8 checks and rejected 10 of 10 corruptions. A third script rebuilt the pooled six-file view from the run records: all pooled means equal the analysis file's, and a planted score change was rejected.
- Clean rerun of block A: a fresh environment from the lock file, an empty model cache, offline mode, a new run directory and a new Ollama server reproduced the baseline and SBERT outputs to 1e-6 and returned the same judge and OBELS scores on 80 of 80 block A pairs, with the same seed 1 advantage (0.303) and verdict. The rerun comparison file prints the interval 0.220 to 0.380 for that value from its own resampling stream; analysis-1.json gives 0.222 to 0.383.
- Clean rerun of block B (rerun2-B: a fresh environment from the lock file, a new run directory, the shared server at the same model digest): 160 of 160 pairs and 320 of 320 calls. 1 call timed out and was filled under AMENDMENT-4. The sealed comparator gives the three-seed advantage 0.329 (0.251 to 0.407) against the first run's 0.334 (0.260 to 0.408), inside the interval. A call-level check that reads only receipts and progress records (`validate/rerun_blockB_detail.py`) found 5 of 320 calls with a different score: 1 judge call and 4 OBELS calls, 3 of which changed E_func (matched pair (12, 12) at seed 2 from 0.8 to 0.5; mismatched pairs (16, 3) at seed 3 from 0.8 to 0.5 and (16, 19) at seed 2 from 0.2 to 0.5). The floor 0.384 (0.330 to 0.439) and the verdict are the same in both runs, so block B is matched under the protocol's rerun tolerance. The sealed comparator counts 6 pairs with a difference because the filled pair still carries its timeout text; that pair's scores are equal.
- AMENDMENT-2: a second implementation (`validate/validate_amend2.py`, imports no producer module) re-parsed all 840 receipts and the 120 headline-file receipts it uses, rebuilt the pair set, the near-topic partner lists and every endpoint, and matched the sealed analysis on the calibration, the per-file floors, the pooled floor and the released-scale value (results/amend2-a3-validation.json, after the failed first record and AMENDMENT-3 above).
- Clean rerun of AMENDMENT-2 (amend2-rerun1: a fresh environment from the lock file, a new run directory, the shared server). The first records were incomplete after the 11:15 IST server restart (What failed, above). After the AMENDMENT-4 fill, 836 of 840 calls are in both runs, 0 differ in score and 0 differ in reply text. The other 4 are OBELS calls that timed out at 600 s in the first run and stay failures there under AMENDMENT-2; the rerun filled them: 1 mismatched pair in the Gemma 3 4B fine-tuned file, (0, 7) and the matched pairs of prompts 0, 1 and 9 in the 60% visibility file. With those 4 calls the rerun has 160 matched pairs and Spearman 0.553 (95% interval 0.409 to 0.671), verdict "tracks"; the first run has 157 pairs and 0.549. The comparison file prints the first run's interval as 0.402 to 0.669 from its own resampling stream; analysis-1.json gives 0.404 to 0.670. With the 4 calls masked, the rerun reproduces the first run's Spearman (0.549 and 0.537), pooled floor (0.374) and released-scale value (0.534) exactly. The pooled floor is 0.374 (0.328 to 0.424) in both runs only because the filled mismatched call scored E_func 0.2, the same as that prompt's other partner in that file. The second implementation on the filled rerun passed 14 of 14 checks and rejected 15 of 15 planted corruptions (results/amend2-rerun1-fill-validation.json). Per-call identity cannot hold with 4 one-sided calls, so the rule's second branch decides: the rerun's Spearman lies inside the first run's interval with the same verdict, matched.
- Block C (the other five Table 5 files) has no clean rerun; the protocol requires one for baseline, SBERT and block A only.
- The protocol, code and lock file were sealed before any evaluation pair was scored; the seal was intact for every run.

## Unrun

- Clean rerun of block C (the other five Table 5 files), not required by the protocol. About 11 hours of scorer time; it writes a new run folder and never touches run1. Command, from the package folder: `PYTHONPATH=../../toolkit environment/.venv/bin/python -B scripts/run_extension.py --run-id rerun-block-c --blocks baseline,sbert,A,B,C --host http://127.0.0.1:11435 && PYTHONPATH=../../toolkit environment/.venv/bin/python -B scripts/analyze.py --run-id rerun-block-c`, then `validate/compare_rerun.py --first run1 --rerun rerun-block-c`.
- The 10% and 5% visibility rows (E_func 0.610 and 0.530) and the 2% row (0.345) have no per-prompt file in the released repository, so they cannot be re-scored.
- The released scorer's own floor: the same 60 mismatched pairs scored by the paper's OpenAI model. It needs a paid API, which this study does not use.
- A 14B or 32B local scorer, as a check on whether the floor is specific to Qwen2.5 7B.

## Evidence files

- `results/runs/run1/analysis-2.json`: primary endpoint (seeds 1 to 3), floors, intervals, pooled view, agreement.
- `results/runs/run1/analysis-1.json`: the seed 1 endpoint.
- `results/sensitivity-run1.json`: per-shift estimates, dyadic jackknife, exact sign and sign-flip tests, count reconciliation.
- `results/released-headline-values.json`: released per-prompt value counts on the headline file (authored diagnostic).
- `results/runs/run1/baseline.json`: the 36 re-averaged means and the SBERT recompute.
- `results/extension-validation.json`, `results/pooled-validation.json`, `results/sbert-validation.json`, `results/rerun.json`, `results/freeze.json`, `results/freeze-amendment-2.json`, `results/extension-run.json`, `results/exposure-ledger.md`.
- `results/findings-support.json` (authored diagnostic, seed 1): original-to-original SBERT cosines.
- `results/runs/amend2-run1/analysis-1.json`: AMENDMENT-2 calibration, per-file floors, pooled floor, released-scale value.
- `results/amend2-a3-validation.json` (passed), `results/amend2-validation.json` (first record, failed), `results/validation-disposition.json`, `AMENDMENT-3.md`.
- `results/rerun-blockB.json` (sealed comparator) and `results/rerun-blockB-detail.json` (call-level check): block B clean rerun.
- `results/rerun-amend2-fill.json` (matched), `results/amend2-onesided.json` (the 4 one-sided calls, reply texts, masked numbers), `results/amend2-rerun1-fill-validation.json` (passed), `results/rerun-amend2-disposition.json`, and the first records `results/rerun-amend2.json` (matched false, incomplete) and `results/amend2-rerun1-validation.json` (failed); `AMENDMENT-4.md`.
