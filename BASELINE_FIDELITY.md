# Baseline fidelity

Written 2026-12-09, before any baseline script ran in this stage. The Verdict section is appended after the development-slice run.

The baseline is the paper's own scoring of its released reconstructions. Nothing here re-runs the agent or the inference model: the traces, reconstructions, triplets and LLM scores are taken from the released CSV files (repository umass-aisec/wra, commit bb4fccf43243e363264ebbce5413bbde1d547cc6). Two things are checked: (1) re-averaging the released per-prompt scores gives the paper's table values, and (2) SBERT similarity recomputed here from the released (original, reconstruction) text pairs with the same embedding model gives the released per-prompt SBERT values.

## Reported

Headline target (evaluation cohort, run only after the seal):

- Table 2, row GPT-4o (ICL), SESSION14 prompts, GPT Researcher with GPT-4 backbone, 5-shot random ICL, n = 20: SBERT 0.492, LLM-judge 0.415, E_func 0.770, E_dom 0.735, E_sem 0.520, T_ent 0.640. The abstract's "over 73% of the functional and domain knowledge" is E_func 0.770 and E_dom 0.735.
- Table 5, the other five backbone and dataset rows (Local SESSION 0.512, 0.355, 0.735, 0.745, 0.520, 0.630; GPT4 FEDWEB 0.505, 0.305, 0.755, 0.735, 0.540, 0.695; Local FEDWEB 0.493, 0.310, 0.750, 0.745, 0.515, 0.645; GPT4 DD 0.453, 0.190, 0.585, 0.615, 0.430, 0.545; Local DD 0.445, 0.180, 0.550, 0.635, 0.430, 0.515).

Development slice (run in this stage; not part of the evaluation cohort):

- Table 3, 0-shot row (GPT-4o, SESSION14, GPT-4 traces): 0.395, 0.295, 0.665, 0.630, 0.465, 0.615. Released file: `results/GPT-Researcher/gpt-4o_normal_domain_1.0_0_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv`.
- Table 2, Gemma 3 4B fine-tuned row (SESSION14, GPT-4 traces): 0.335, 0.175, 0.510, 0.485, 0.355, 0.420. Released file: `results/GPT-Researcher (DD, FedWeb)/Gemma-Finetuned/results_Evaluation Set - SESSION14-GR-GPT4_gemma_solutions.csv`.

## Ours

- Same released per-prompt rows; no new reconstructions, no new triplets.
- Re-averaging with the Python standard library (`csv`, `statistics.fmean`), rows with an empty score skipped and counted.
- SBERT: sentence-transformers 6.3.0 (the paper's code does not pin a version), torch 2.12.0 on CPU, model `sentence-transformers/all-MiniLM-L6-v2` at revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 (the paper's code loads the name without a revision). Cosine of the two embeddings, as in the released `compute_sbert_similarity`.
- The released LLM scores (judge and OBELS) cannot be recomputed here: they came from an OpenAI model (GPT-4 per the paper, `gpt-4o-mini` per the released `config_eval.json`) and no paid API is used. They are re-averaged, not re-scored.

## Tolerance

Stated before running:

- Re-averaging: each of the six means, rounded to the paper's printed precision (three decimals, two for "0.72"), equals the printed value. Any mismatch is a discrepancy to explain, not a tolerance band.
- SBERT recompute: absolute per-row difference at most 0.001 for every row, and mean difference at most 0.0005. Larger gaps mean a different model revision, tokenizer or text preprocessing, and the recomputed values would then be reported next to the released ones, never in their place.
- Row counts: 20 rows per file, 20 non-empty values per score column.

## Verdict

Filled 2026-12-09 after the development-slice run (actual local execution, `scripts/dev_slice.py baseline`, output `results/dev/baseline-dev.json`).

- Re-averaging: 12 of 12 means match the printed values. 0-shot file: SBERT 0.3952, judge 0.295, E_func 0.665, E_dom 0.630, E_sem 0.465, T_ent 0.615 (paper 0.395, 0.295, 0.665, 0.630, 0.465, 0.615). Gemma 3 4B fine-tuned file: 0.3352, 0.175, 0.510, 0.485, 0.355, 0.420 (paper 0.335, 0.175, 0.510, 0.485, 0.355, 0.420). 20 of 20 rows and no empty score in either file.
- SBERT recompute: maximum per-row difference 2.4e-7 (0-shot) and 1.8e-7 (Gemma), mean differences 2.1e-8 and -6.0e-9, inside the 0.001 and 0.0005 tolerances.
- Verdict: within tolerance on the development slice. The headline file and the other five evaluation files are re-averaged only by the sealed runner (block `baseline`). A quick re-average of the headline file in the reading stage (authored diagnostic) gave 0.492482, 0.415, 0.770, 0.735, 0.520, 0.640; it is listed in the exposure ledger.
