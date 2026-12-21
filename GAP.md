# Gap

Paper: Jeong, Teymoorianfard, Kumar, Houmansadr, Bagdasarian, "Network-Level Prompt and Trait Leakage in Local Research Agents", USENIX Security 2026, arXiv:2508.20282 v3.

## Demonstrated

- A passive network observer who sees only the ordered list of domains a research agent contacts can write a prompt that resembles the user's prompt. Main setting: GPT Researcher in deep mode, GPT-4 backbone, TREC Session 2014 topics, GPT-4o with 5 random in-context examples, 20 held-out prompts.
- Headline (Table 2): SBERT 0.492, LLM-judge 0.415, OBELS functional 0.770, domain 0.735, semantic 0.520, entity 0.640. The abstract turns E_func and E_dom into "recovers over 73% of the functional and domain knowledge".
- The attack degrades gracefully with partial visibility (Table 11: E_func 0.750 at 80% of domains, 0.345 at 2%), transfers across three agents and three proxy datasets (Tables 4 and 5), and decoy queries lower but do not remove it (Table 8).
- Assumptions: plaintext DNS or SNI, a full session as the upper bound, proxy prompts from TREC, and LLM scoring (one model does triplet extraction, the judge and OBELS).

## Reproducible here

- Released per-prompt outputs for every prompt-recovery row are in the repository (no license, kept private). Re-averaging reproduces the printed values: in this stage, 12 of 12 means on the two development files matched (Table 3 0-shot and Table 2 Gemma 3 4B fine-tuned), and SBERT recomputed from the released pairs differed from the released per-row values by at most 2.4e-7.
- Not reproducible here: new traces (needs live agents and paid APIs), the paper's GPT-4 or gpt-4o-mini scoring (paid API). The LLM scoring can only be re-run with a local open-weight judge, which is a different instrument and must be calibrated against the released scores.

## Weakness

- No chance floor. Every metric is reported only for matched (prompt, reconstruction) pairs. Nothing says what score a reconstruction gets when compared with a different user's prompt from the same benchmark. Without that number, 0.770 cannot be read as "77% of the intent leaked".
- Reasons the floor may be high for OBELS: the template asks the scorer to "Be generous in identifying partial matches"; the score anchors are 1.0, 0.8, 0.5, 0.2, 0.0; the triplet intents come from a small fixed list ("learn", "explore", "get_info"), so two unrelated prompts often share an intent; all prompts share the TREC genre ("Find web pages about..."). In the headline file 18 of 20 functional scores are exactly 0.8, which is what a near-constant score looks like.
- The SBERT floor is measurable without any LLM: on the development files the wrong-trace SBERT mean is 0.069 (0-shot) against a true-pair mean of 0.395, so SBERT itself has a low floor. The open question is the LLM-scored dimensions that the abstract quotes.
- Smaller points carried from reading: the judge model is GPT-4 in the text and `gpt-4o-mini` in the released config; the fixed `random_state=42` gives all 20 test traces the same five ICL examples; test prompts 1 and 6 of SESSION14 are near-duplicate topics (SBERT cosine 0.906 between originals).

## Prior work

- The paper itself reports no placebo, mismatched-pair or prior-only baseline for prompt recovery (read in full, 20 of 20 pages). Its 0-shot row (Table 3, E_func 0.665) is an attacker without examples, not an attacker without the trace.
- PrivacyTrace (arXiv:2610.41885, 2026), which cites the paper, reports profile inference from MCP tool-call traces against "prior-based guessing" (26.25% against 17.97%). That is the same control idea in a sibling setting; it does not re-score this paper's outputs.
- LLM-judge bias work (Zheng et al., arXiv:2306.05685; Wang et al., arXiv:2305.17926) documents position and leniency biases but not a floor for this metric.
- Prompt inversion work (Morris et al., arXiv:2311.13647; Zhang, Morris and Shmatikov, arXiv:2405.15012) scores against matched pairs with exact-match and BLEU style metrics, where the floor is near zero by construction.

## Outcomes

- Useful: a trace-attributable functional score (true minus wrong-trace, same local scorer) with a 95% interval on the headline 20 prompts, plus the floor itself. A floor of 0.30 or more would mean a large part of the "over 73%" is the scorer, not the trace; a floor at or below 0.15 would support the paper's reading. Either answer is reportable.
- Tie: the floor lands between those bounds, or the local scorer disagrees with the released scores so much (agreement on true pairs below the protocol's bar) that the floor cannot be carried over to the paper's numbers. Then the result is reported as a property of the local scorer only.
- Failure: the local runs do not finish, or more than 10% of calls fail to parse. Then only the SBERT floor (deterministic, no LLM) is reported.

## Fix round 1 note (12 Dec 2026)

This file was written on 9 Dec, before the run, and is kept as written. Two lines above no longer match the study's wording. The endpoint is now called the matched vs same-file-mismatched advantage, not a "trace-attributable" score: changing the paired prompt also changes the reference text and its triplets, and partners share the TREC genre and the attacker's in-context examples. A floor of 0.30 or more therefore mixes the benchmark's shared intent, the attacker's prior and the scorer's leniency; it does not show that part of the "over 73%" is the scorer alone. See FINDINGS.md, Limits.
