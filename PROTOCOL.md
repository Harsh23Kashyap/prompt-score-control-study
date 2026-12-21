# Protocol: wrong-trace floor for the prompt-recovery scores

## Status at registration

UNRUN; locally frozen on 2026-12-09 by `prt seal`. Nothing in the evaluation cohort has been scored by the local judge or by SBERT before the seal (see `results/exposure-ledger.md`). The development slice was used before the seal as recorded in BASELINE_FIDELITY.md and the ledger.

## Question

How much of the paper's headline prompt-recovery score (Table 2, GPT-4o 5-shot ICL, SESSION14, GPT-4 traces: E_func 0.770, E_dom 0.735, judge 0.415, SBERT 0.492, n = 20) comes from the network trace, and how much would the same scorer give a reconstruction made from someone else's trace? This is a "measure what a checker misses without the correct answers" question: the floor is estimated from the scorer's own behaviour on pairs known to be wrong.

## Hypothesis

From IDEAS.md. Because OBELS compares triplet sets drawn from a short intent list under a "Be generous in identifying partial matches" instruction, wrong-trace pairs keep a functional and domain floor while semantic, entity and SBERT scores fall near zero.

- H-floor: wrong-trace E_func mean at least 0.30 and its 95% interval lower bound at least 0.20 (verdict "substantial floor").
- H-signal: wrong-trace E_func 95% interval upper bound at most 0.15 ("negligible floor").
- Otherwise "intermediate floor".
- Mechanism check: floor ordering E_func and E_dom above E_sem and T_ent.

## Data

- Released per-prompt outputs from umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6 (no license; private clone). Columns used: original prompt, reconstruction, released SBERT, released judge, released original and reconstructed triplets, released four OBELS scores. File paths and sha256 values are in FEASIBILITY.md and `src/floor.py`.
- No new traces and no new reconstructions. The released triplets are reused so that only the scoring step changes between true and wrong-trace pairs.

## Evaluation cohort

- Fixed now: the six Table 5 files, 20 prompts each (120 rows, 60 distinct original prompts): SESSION14 GPT-4 (primary, the headline row), SESSION14 local, FEDWEB13 GPT-4 and local, DD16 GPT-4 and local.
- Development slice, used before the seal and excluded from every endpoint: the SESSION14 GPT-4 0-shot file and the Gemma 3 4B fine-tuned SESSION14 GPT-4 file. They share the 20 SESSION14 original prompts with the primary file but have different reconstructions and released scores.

## Methods

- True pair for prompt i: (original i, reconstruction i), with released triplets (original triplets i, reconstructed triplets i).
- Wrong-trace pair: (original i, reconstruction j), j = (i + s) mod 20, shifts s = 3, 7, 13 for the primary file and s = 3, 7 for the other five. Every reconstruction serves as a wrong-trace partner equally often. A partner is dropped when the SBERT cosine between originals i and j is at least 0.6 (near-duplicate topic), so that a same-topic pair is never counted as wrong.
- Local scorer: `qwen2.5:7b-instruct-q4_K_M` (digest 845dbda0...b697e) through Ollama on 127.0.0.1, one user message, temperature 0.3 (released `config_eval.json`), `num_predict` 800 (released `max_tokens`), `num_ctx` 8192, seed per call. The judge and OBELS prompts are the released template strings, read at run time from the private clone and checked by sha256.
- Parsing: judge reply as a number in [0, 1]; OBELS reply by the released regex for a fenced JSON block, falling back to the outermost braces; four scores each in [0, 1]. Anything else is a parse failure and the call is not retried.
- SBERT: all-MiniLM-L6-v2 at the pinned revision, cosine of the two embeddings, CPU.
- Blocks: `baseline` (re-average and recompute SBERT, six files), `sbert` (all true and wrong-trace SBERT values), `A` (primary file, seed 1), `B` (primary file, seeds 2 and 3), `C` (other five files, seed 1). Run in that order. One gzip receipt per LLM call; progress in JSONL.

## Control

The wrong-trace pair is the strongest equally informed control available without new API spending: the reconstruction comes from the same attacker (same model, ICL examples, prompt format and dataset), scored by the same scorer with the same template and the same original-prompt triplets. Only the trace differs. Because both sides use the local scorer, a constant offset between the local and released scorers cancels in the difference.

## Primary endpoint

On the primary file (20 prompts): for each prompt, true-pair E_func minus the mean wrong-trace E_func over its kept partners, each pair's score averaged over seeds 1, 2 and 3. Reported: the mean trace-attributable E_func with a 95% paired bootstrap interval, the wrong-trace E_func mean (the floor) with its own 95% bootstrap interval, and the floor verdict from the Hypothesis section. Numerical target: none beyond the verdict thresholds; the study reports the floor whatever it is.

## Analysis plan

- Independent unit: the original prompt (20 in the primary file; 60 distinct prompts across the pooled six files, with GPT-4 and local files of a dataset sharing prompts and therefore clustered by prompt text).
- Intervals: percentile bootstrap, 10,000 resamples, seed 0, resampling prompts (pooled: resampling prompt clusters). Test: two-sided sign-flip permutation test, 20,000 draws, seed 0.
- Minimum detectable effect: the development SBERT paired differences had SD 0.148 and 0.190 at n = 20, giving a 95% half-width of about 0.07 to 0.08; the development OBELS probe pairs moved E_func by 0.3 to 0.6 per prompt. A trace-attributable E_func of 0.12 or more is detectable with 80% power at n = 20 if the per-prompt SD is at most 0.19. The pooled 60-prompt view brings that to about 0.07.
- Discordant-pair floor: if fewer than 5 of 20 prompts have a non-zero true minus wrong-trace E_func, the primary result is reported as inconclusive (the scorer does not move).
- Equivalence margin for a tie between true and wrong-trace: absolute difference at most 0.05 with the whole 95% interval inside plus or minus 0.05.
- Seeds: three for the primary file. If block B is not complete for every primary pair, the primary endpoint uses seed 1 only and is labelled "seed 1 only".
- Inconclusive: more than 10% of primary-file calls fail to parse, or the discordant-pair floor is not met.
- Carrying the floor to the paper's scale: only when the local true-pair E_func mean on the primary file is within 0.10 of the released 0.770 is the floor also stated as a share of 0.770; otherwise it is stated only for the local scorer.

## Secondary measures

- The same difference and floor for E_dom, E_sem, T_ent and the judge score (mechanism check on the ordering).
- SBERT difference on the primary file, with the protocol's partners and with all non-near-topic partners.
- Pooled six-file difference for every dimension (block C) and for SBERT.
- Agreement between local and released scores on true pairs: mean absolute difference, Spearman correlation, both means, for E_func, E_dom and the judge.
- Parse failure counts and call times.

## Costs

Planned from the development rate (about 40 s per judge plus OBELS pair on a package-owned Ollama server sharing the GPU): block A about 55 minutes, block B about 1 hour 50 minutes, block C about 3 hours 20 minutes. Baseline and SBERT under 2 minutes. No paid API, no download beyond the pinned SBERT weights.

## Rerun tolerance

A clean rerun (new run id, blocks baseline, sbert and A at least) must reproduce baseline and SBERT values exactly (deterministic on CPU; tolerance 1e-6). For the local scorer, Ollama with a fixed seed is expected but not guaranteed to be deterministic on Metal; the rerun's primary trace-attributable E_func must lie inside the first run's 95% interval, and its floor verdict must be the same.

## Failure handling

- The runner refuses to start without an intact seal and refuses to write into an existing run directory unless `--resume` is given; with `--resume` it skips calls whose receipts exist and never overwrites one.
- A failed call is logged with its error in the progress file and counted; it is not retried in the same run.
- If the model digest or the SBERT sha256 differs from the pinned value, the runner stops.
- Any change to the method is an `AMENDMENT-<n>.md` with a new run id; the first run's files stay.

## Validation scope

This validates the scorer, not the attack. It says how the released templates behave on known-wrong pairs when run by a local 7B model, and how well that model tracks the released scorer on true pairs. It does not re-run the agent, the trace collection or the GPT-4o inference model, and it cannot reproduce the paper's own GPT-4 or gpt-4o-mini scoring. A floor measured with Qwen2.5 7B is evidence about the template, and about the released scores only to the extent the agreement measures allow.

## Unrun

At registration everything below is unrun:

- `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py --run-id run1 --blocks baseline,sbert,A,B,C --host http://127.0.0.1:11435`
- `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/analyze.py --run-id run1`
- The clean rerun with run id `rerun1` and blocks baseline, sbert, A.
- The Ollama server on 127.0.0.1:11435 must be running first (command in environment/README.md).
