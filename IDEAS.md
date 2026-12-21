# Ideas

## Candidates

1. Wrong-trace placebo floor (chosen). Score each released reconstruction against a different prompt from the same file, with the released templates and released triplets, and subtract that floor from the true-pair score. Cost: about 1,080 local LLM calls; SBERT part is seconds.
2. Seed-variance of the scorer. Re-score the released true pairs several times with the local judge to see how much of the gap between table rows (for example 0.770 against 0.735) is scorer noise. Cheaper than 1 but answers a narrower question; folded into 1 as the three-seed design on the primary file.
3. Near-duplicate leakage between ICL pool and test set. Check whether test prompts with a near-duplicate topic in the training pool (SESSION14 has repeated Swahili topics) score higher. Needs the Hugging Face split files and is limited to a handful of prompts; too few units for an interval.
4. Order ablation. The released trace sampler shuffles domain order even at 100% visibility; compare against in-order traces. Needs new GPT-4o reconstructions (paid API) or a local inference model that the paper did not use for the headline; not a re-scoring of the paper's outputs.
5. Visibility curve with the floor. Apply the floor to the released 0.2 and 0.4 visibility files to see where the trace-attributable score reaches zero. Good follow-up once 1 exists; secondary because the headline claim is the 100% row.
6. Judge identity check. Re-score with two local judges and see which one tracks the released scores better, as indirect evidence on the GPT-4 against gpt-4o-mini question. Indirect at best; the released CSVs carry no model field.

## Novelty check

Searched on 2026-12-09 for about 10 minutes: arXiv API by ID and keyword, and OpenAlex for works citing the paper (OpenAlex work W7116307534, 11 citing works listed).

- The paper (arXiv:2508.20282 v3): no mismatched-pair, placebo or prior-only control for prompt recovery; the 0-shot row removes examples, not the trace.
- PrivacyTrace, "How Much Can Tool Calls Reveal About You?" (https://arxiv.org/abs/2610.41885): compares trace-based inference against "prior-based guessing" for user profiles from MCP traces. Closest in spirit; different setting and metric; does not touch this paper's scores.
- SPILLage (https://arxiv.org/abs/2602.13516), AgentTell (https://arxiv.org/abs/2609.32915), "Actions Speak Louder than Words" (https://arxiv.org/abs/2611.27046) and the cloud LLM traffic benchmark (https://arxiv.org/abs/2609.31877): cite the paper and study related leakage; abstracts read, none re-scores its prompt-recovery outputs or reports a floor for OBELS.
- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (https://arxiv.org/abs/2306.05685) and Wang et al., "Large Language Models are not Fair Evaluators" (https://arxiv.org/abs/2305.17926): judge biases in general; no floor for this template.
- Morris et al., "Language Model Inversion" (https://arxiv.org/abs/2311.13647) and Zhang, Morris and Shmatikov, "Extracting Prompts by Inverting LLM Outputs" (https://arxiv.org/abs/2405.15012): matched-pair metrics only.

Result: no work found that measures the chance floor of OBELS or of this judge template, or re-scores this paper's released reconstructions. The prior-baseline idea itself is not new (PrivacyTrace uses one); applying it to this paper's headline is.

## Chosen hypothesis

Mechanism: OBELS scores triplet sets, not prompts. Intents come from a short fixed list and the template asks for generous partial alignment, so two unrelated SESSION14 prompts often share an intent ("learn") and a broad source type. The functional and domain dimensions should therefore keep a floor when the reconstruction comes from the wrong trace, while the semantic and entity dimensions (which compare entities) and SBERT should drop close to zero.

Predictions that can be told apart, scored by the same local judge on true and wrong-trace pairs of the 20 headline prompts:

- H-floor (scorer generosity): wrong-trace E_func mean at least 0.30 with the 95% interval's lower bound at least 0.20, and the floor ordered E_func and E_dom above E_sem and T_ent.
- H-signal (paper's reading): wrong-trace E_func interval upper bound at most 0.15; the trace-attributable E_func close to the raw score.
- Intermediate: anything between, reported as such with its interval.

Under every outcome the trace-attributable score (true minus wrong-trace) is reported with a paired bootstrap interval and a sign-flip test. A small development probe (one prompt per development file) gave true E_func 0.8 and wrong-trace E_func 0.2, which does not decide between the hypotheses.
