# Claims

Every sentence and number that may appear on the site or in the email. Evidence paths are relative to the package root; `#/` marks a JSON pointer. Headline-file local scorer numbers average seeds 1, 2 and 3; the other five files use seed 1. Fix round 1 (12 Dec 2026) replaced the earlier C5 (a share of the paper's 0.770) with a within-scorer share, renamed the endpoint to a matched vs same-file-mismatched advantage, and added C18 to C20. After AMENDMENT-2 finished (12 Dec 2026, 09:26 IST), C20 reports its calibration in place of the earlier unrun note, and C21 to C23 add its floor, its model-based released-scale value and its validation history. After the clean reruns finished (12 Dec 2026, block B at 17:30 and AMENDMENT-2 at 19:35 IST), C14 reports the block B clean rerun in place of the earlier seed 1 co-report, and C24 and C25 add the AMENDMENT-2 clean rerun and its incomplete first record.

## C1

Re-averaging the released per-prompt scores reproduces 36 of 36 means in Tables 2 and 5 at the printed precision, including the headline SBERT 0.492, judge 0.415, E_func 0.770 and E_dom 0.735.

- Label: released-output replay
- Evidence: `results/runs/run1/baseline.json#/SESSION14-GPT4/means`, `results/extension-validation.json#/checks/9`
- Display values: 36, 36, 2, 5, 0.492, 0.415, 0.770, 0.735

## C2

SBERT recomputed from the released text pairs with all-MiniLM-L6-v2 matches the released values to within 6.0e-7 on all 120 rows.

- Label: actual local execution
- Evidence: `results/runs/run1/baseline.json#/SESSION14-GPT4/sbert_recompute/max_abs_diff`, `results/sbert-validation.json#/recomputed/files`
- Display values: 6.0e-7, 120

## C3

Scored against a different prompt from the same file, a released reconstruction still gets a functional score of 0.384 (95% interval 0.330 to 0.439; 60 mismatched pairs over 20 prompts, each pair scored with 3 seeds).

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims/func/placebo_mean`, `results/runs/run1/analysis-2.json#/primary_file/dims/func/placebo_ci95`, `results/runs/run1/analysis-2.json#/primary_seeds_used`
- Display values: 0.384, 95%, 0.330, 0.439, 60, 20, 3

## C4

The matched vs same-file-mismatched advantage in functional score, per prompt, is 0.334 (95% interval 0.260 to 0.408) against 0.718 on the matched pairs with the same local scorer.

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims/func/diff`, `results/runs/run1/analysis-2.json#/primary_file/dims/func/true_mean`
- Display values: 0.334, 95%, 0.260, 0.408, 0.718

## C5

Within the local scorer, the mismatched-pair floor is 0.384 of the matched-pair 0.718, about 53%; the released scorer's floor on these pairs is unmeasured.

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims/func/placebo_share_of_true`, `results/runs/run1/analysis-2.json#/primary_file/dims/func/placebo_mean`, `results/runs/run1/analysis-2.json#/primary_file/dims/func/true_mean`
- Display values: 0.384, 0.718, 53%

## C6

The LLM judge and SBERT fall to 0.058 and 0.130 on mismatched pairs, against 0.493 and 0.492 on matched pairs, so they separate a reconstruction's own prompt from another far more than the OBELS functional score does.

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims/judge`, `results/runs/run1/analysis-2.json#/sbert_primary`
- Display values: 0.058, 0.130, 0.493, 0.492

## C7

Matched vs mismatched advantage on the headline file: judge 0.436 (95% interval 0.347 to 0.522), SBERT 0.363 (95% interval 0.293 to 0.434).

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims/judge/diff`, `results/runs/run1/analysis-2.json#/sbert_primary/shifts`
- Display values: 0.436, 95%, 0.347, 0.522, 0.363, 0.293, 0.434

## C8

Pooled over all six Table 5 files, the matched vs mismatched functional advantage is 0.236 (95% interval 0.185 to 0.286; 120 rows in 60 prompt clusters).

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/pooled/func`, `results/pooled-validation.json#/pooled/func`
- Display values: 6, 5, 0.236, 95%, 0.185, 0.286, 120, 60

## C9

Limitation: every OBELS dimension keeps a mismatched-pair floor between 0.38 and 0.49 on the headline file, so the predicted ordering (function and domain above semantic and entity) did not hold and the study does not explain why the floor is high.

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/primary_file/dims`
- Display values: 0.38, 0.49

## C10

The released functional score is 0.8 for 18 of the 20 headline prompts, so per-prompt agreement with the local scorer cannot be measured on that file (Spearman 0.15 is uninformative); the released judge takes 10 distinct values there and agrees well (Spearman 0.94).

- Label: authored diagnostic
- Evidence: `results/released-headline-values.json#/dims/func/value_counts`, `results/released-headline-values.json#/dims/judge/distinct_values`, `results/runs/run1/analysis-2.json#/agreement_true_pairs/func/SESSION14-GPT4/spearman`, `results/runs/run1/analysis-2.json#/agreement_true_pairs/judge/SESSION14-GPT4/spearman`
- Display values: 0.8, 18, 20, 0.15, 10, 0.94

## C11

Pooled over all six Table 5 files, the matched vs mismatched SBERT advantage is 0.287 (95% interval 0.242 to 0.331; 120 rows in 60 prompt clusters).

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/pooled/sbert_all_partners`
- Display values: 6, 5, 0.287, 95%, 0.242, 0.331, 120, 60

## C12

In DD16 the mean SBERT cosine between two different original prompts is 0.451, against 0.091 in SESSION14 and 0.116 in FEDWEB13, and its SBERT floor is 0.30 to 0.33 against 0.12 to 0.15.

- Label: authored diagnostic
- Evidence: `results/findings-support.json#/original_to_original_sbert`, `results/sbert-validation.json#/recomputed/files`
- Display values: 16, 0.451, 0.091, 14, 0.116, 13, 0.30, 0.33, 0.12, 0.15

## C13

Three checks that do not import the producer code passed: 17 of 17 and 8 of 8 checks, 14 of 14 and 10 of 10 planted corruptions rejected, and the pooled six-file means rebuilt exactly.

- Label: separately implemented local validation
- Evidence: `results/extension-validation.json#/passed`, `results/sbert-validation.json#/passed`, `results/pooled-validation.json#/passed`
- Display values: 17, 17, 8, 8, 14, 14, 10, 10

## C14

A clean rerun from fresh environments matched both blocks of the headline file: block A returned the same judge and OBELS scores on 80 of 80 pairs (seed 1 advantage 0.303), and with block B the three-seed advantage is 0.329 (95% interval 0.251 to 0.407), inside the first run's 0.334 (0.260 to 0.408), with 5 of 320 block B calls scoring differently.

- Label: clean rerun
- Evidence: `results/rerun.json#/llm_calls_identical_to_first_run`, `results/rerun.json#/primary_endpoint/rerun`, `results/rerun.json#/matched`, `results/rerun-blockB.json#/clean_rerun_endpoint/mean`, `results/rerun-blockB.json#/clean_rerun_endpoint/ci95`, `results/rerun-blockB.json#/first_run_endpoint`, `results/rerun-blockB-detail.json#/calls_differing`, `results/rerun-blockB-detail.json#/calls_compared`, `results/rerun-blockB-detail.json#/matched`
- Display values: 80, 80, 0.303, 0.329, 95%, 0.251, 0.407, 0.334, 0.260, 0.408, 5, 320

## C15

The paper's scores came from an OpenAI model (GPT-4 in the text, gpt-4o-mini in the released config); this study used Qwen2.5 7B Instruct at 4-bit, so the floor of the released scorer is unmeasured.

- Label: actual local execution
- Evidence: `results/runs/run1/meta-1796761948.json`, `BASELINE_FIDELITY.md`, `PROTOCOL.md`
- Display values: none

## C16

540 pair-seed records were planned and scored with 0 call errors and 0 parse failures; 16 DD16 records whose partners the sealed near-topic rule had listed before scoring were left out, so 524 are analysed.

- Label: actual local execution
- Evidence: `results/runs/run1/analysis-2.json#/calls_merged`, `results/runs/run1/analysis-2.json#/call_errors`, `results/extension-validation.json#/recomputed/calls`, `results/sensitivity-run1.json#/count_reconciliation`
- Display values: 540, 0, 0, 16, 16, 524

## C17

The floor depends on the benchmark: in DD16 the functional advantage is 0.100 (95% interval 0.010 to 0.203) for GPT-4 traces and 0.080 (95% interval -0.015 to 0.183) for local traces, an interval that crosses zero.

- Label: separately implemented local validation
- Evidence: `results/pooled-validation.json#/per_file/DD16-GPT4/func`, `results/pooled-validation.json#/per_file/DD16-local/func`
- Display values: 16, 0.100, 95%, 0.010, 0.203, 0.080, -0.015, 0.183

## C18

Sensitivity checks, written after the results were seen: per shift the functional advantage is 0.342, 0.333 and 0.328 (shifts 3, 7 and 13); a leave-one-prompt-out jackknife that removes each prompt in both roles gives 95% interval 0.240 to 0.429; the exact sign test gives 20 of 20 prompts positive, p = 1.9e-6.

- Label: actual local execution
- Evidence: `results/sensitivity-run1.json#/per_shift/3/diff_mean`, `results/sensitivity-run1.json#/per_shift/7/diff_mean`, `results/sensitivity-run1.json#/per_shift/13/diff_mean`, `results/sensitivity-run1.json#/dyadic_jackknife/ci95`, `results/sensitivity-run1.json#/exact_sign_test`
- Display values: 0.342, 0.333, 0.328, 3, 7, 13, 95%, 0.240, 0.429, 20, 20, 1.9e-6

## C19

The headline test is development-informed: before the seal, mismatched-pair probes ran on two development files that share the headline file's 20 original prompts.

- Label: authored diagnostic
- Evidence: `results/exposure-ledger.md`
- Display values: 20

## C20

On matched pairs in 8 released files where the released functional score varies (AMENDMENT-2, sealed before scoring), the local and released functional scores have Spearman 0.549 (95% interval 0.404 to 0.670; 157 pairs in 20 prompt clusters), so under the sealed rule the local scorer tracks the released one.

- Label: actual local execution
- Evidence: `results/runs/amend2-run1/analysis-1.json#/calibration_primary/spearman`, `results/runs/amend2-run1/analysis-1.json#/calibration_primary/spearman_ci95`, `results/runs/amend2-run1/analysis-1.json#/calibration_primary/pairs`, `results/runs/amend2-run1/analysis-1.json#/calibration_primary/prompts`, `results/runs/amend2-run1/analysis-1.json#/calibration_primary/verdict`
- Display values: 8, 0.549, 95%, 0.404, 0.670, 157, 20

## C21

Across the 8 files the local mismatched-pair floor stays between 0.307 and 0.412; pooled, it is 0.374 (95% interval 0.328 to 0.424), beside the paper's 0.345 at 2% visibility, a number from a different scorer on a file that is not released.

- Label: actual local execution
- Evidence: `results/runs/amend2-run1/analysis-1.json#/pooled_floor_func`, `results/runs/amend2-run1/analysis-1.json#/beside_paper_2pct`, `results/runs/amend2-run1/analysis-1.json#/files/S14-gemma3-4b-FT/floor/func/mean`, `results/runs/amend2-run1/analysis-1.json#/files/S14-vis0.6/floor/func/mean`
- Display values: 8, 0.307, 0.412, 0.374, 95%, 0.328, 0.424, 0.345, 2%

## C22

Passed through the line fitted on matched pairs, the pooled floor predicts 0.534 on the released scale (0.466 to 0.603, resampling prompts for the line only); this is model-based, and the released scorer's own floor stays unmeasured.

- Label: actual local execution
- Evidence: `results/runs/amend2-run1/analysis-1.json#/released_scale_floor_transfer`
- Display values: 0.534, 0.466, 0.603

## C23

The first second-implementation check of AMENDMENT-2 failed because it pooled a prompt's values differently where 2 calls were missing; under AMENDMENT-3 it passed 14 of 14 checks and rejected 15 of 15 planted corruptions.

- Label: separately implemented local validation
- Evidence: `results/amend2-validation.json#/passed`, `results/amend2-a3-validation.json#/passed`, `results/amend2-a3-validation.json#/corruptions_applicable_rejected`, `results/validation-disposition.json`, `AMENDMENT-3.md`
- Display values: 2, 14, 14, 15, 15

## C24

The clean rerun of AMENDMENT-2 matched: 836 of 840 calls are in both runs with 0 differing, and the other 4, first-run timeouts filled only in the rerun, move the Spearman to 0.553 (95% interval 0.409 to 0.671; 160 pairs) from 0.549 on 157 pairs, with the same verdict.

- Label: clean rerun
- Evidence: `results/rerun-amend2-fill.json#/calls_compared`, `results/rerun-amend2-fill.json#/calls_differing`, `results/rerun-amend2-fill.json#/calls_in_one_run_only`, `results/rerun-amend2-fill.json#/primary/rerun`, `results/rerun-amend2-fill.json#/primary/rerun_ci95`, `results/rerun-amend2-fill.json#/primary/first`, `results/rerun-amend2-fill.json#/matched`, `results/amend2-rerun1-fill-validation.json#/calibration_primary/pairs`, `results/runs/amend2-run1/analysis-1.json#/calibration_primary/pairs`, `results/amend2-onesided.json#/masked_equals_first`, `results/rerun-amend2-disposition.json#/matched`
- Display values: 2, 836, 840, 0, 4, 0.553, 95%, 0.409, 0.671, 160, 0.549, 157

## C25

The first record of that rerun reads matched false because a shared-server restart left 369 of 840 calls without a receipt; of the 233 pair records present in both runs, 0 differed, and AMENDMENT-4 filled only the missing calls.

- Label: clean rerun
- Evidence: `results/rerun-amend2.json#/matched`, `results/rerun-amend2.json#/calls_compared`, `results/rerun-amend2.json#/calls_differing`, `results/rerun-amend2-disposition.json#/first_record_reason`, `results/validation-disposition.json`, `AMENDMENT-4.md`
- Display values: 369, 840, 233, 0, 4
