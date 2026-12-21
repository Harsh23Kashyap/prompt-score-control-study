# Paper selection: Eugene Bagdasarian (UMass Amherst)

Checked 2026-12-09. Candidate list built from OpenAlex works for ORCID 0000-0002-7994-6469 from 2023 on (32 works), then arXiv metadata and the papers themselves. Affiliation for every candidate is from OpenAlex authorships and the paper's first page. Licenses were read from LICENSE files on raw.githubusercontent.com (HEAD of the default branch); "no LICENSE" means LICENSE and LICENSE.md both returned HTTP 404.

Gate columns: authorship (he is an author, UMass affiliation), access (open full text), artifact (code or released outputs at the cited URL), data (public, license known), compute fit (CPU-only Apple laptop, free tools, no paid API), scale (the headline effect still shows at a scale this laptop can run).

Substance scores: scientific value /30, centrality to his current work /25, headroom for one new result /20, scale invariance /15, application and fit /10.

## 1. Network-Level Prompt and Trait Leakage in Local Research Agents

- Venue, year: USENIX Security 2026; arXiv:2508.20282 v3 (15 Jan 2026).
- Authors: Hyejun Jeong, Mohammadreza Teymoorianfard, Abhinav Kumar, Amir Houmansadr, Eugene Bagdasarian (last author, 5 of 5; University of Massachusetts Amherst on the paper and in OpenAlex).
- Open access: https://arxiv.org/abs/2508.20282 and https://www.usenix.org/system/files/usenixsecurity26-jeong.pdf
- Code: https://github.com/umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6. No LICENSE file in the repository root (checked in a shallow clone and on raw.githubusercontent.com). Code stays in private/; any public scoring code is a fresh reimplementation.
- Data: released per-prompt result CSVs inside the repo (original prompt, domain sequence, reconstruction, SBERT, LLM-judge, triplets and four OBELS scores per prompt); traces and prompts on Hugging Face, juniworld/prompt_inference_traces, revision dd1e0a53fa1bf85edc28efe505d3ae8301beaa56, license MIT (dataset card).
- Gate: authorship PASS; access PASS; artifact PASS (released outputs for the headline row); data PASS; compute fit PASS (re-averaging takes seconds; SBERT all-MiniLM-L6-v2 runs on CPU; a local judge runs through Ollama, which is installed); scale PASS (the headline row has n = 20 prompts, so the paper's own scale fits on this laptop). Trace collection needs live web plus API keys and is out of scope; the study works from released traces and outputs.
- Scores: value 26, centrality 24, headroom 17, scale invariance 14, fit 9. Total 90.

## 2. OverThink: Slowdown Attacks on Reasoning LLMs

- Venue, year: arXiv 2025 (2502.02542 v5).
- Authors: Abhinav Kumar, Jaechul Roh, Ali Naseh, Marzena Karpinska, Mohit Iyyer, Amir Houmansadr, Eugene Bagdasarian (7 of 7; UMass Amherst in OpenAlex).
- Open access: https://arxiv.org/abs/2502.02542
- Code: a repository github.com/akumar2709/OVERTHINK_public exists (HTTP 200) but has no LICENSE file; the PDF download was truncated twice, so I could not confirm the paper links that repository.
- Data: not checked (paper text not readable here).
- Gate: authorship PASS; access PASS; artifact UNVERIFIED; compute fit FAIL as a primary target (the headline effect, per the title, is slowdown of reasoning LLMs, a token-count and latency measurement; the selection rules steer away from wall-clock timing studies). I read only the metadata for this paper.
- Scores: value 24, centrality 18, headroom 14, scale invariance 6, fit 6. Total 68.

## 3. Throttling Web Agents Using Reasoning Gates

- Venue, year: arXiv 2025 (2509.01619 v1).
- Authors: Abhinav Kumar, Jaechul Roh, Ali Naseh, Amir Houmansadr, Eugene Bagdasarian (5 of 5; UMass Amherst).
- Open access: https://arxiv.org/abs/2509.01619
- Code: the paper says "Code available at https://github.com/umass-aisec/throttlingweb-agent"; that URL returned HTTP 404 on 2026-12-09.
- Gate: authorship PASS; access PASS; artifact FAIL.
- Scores: value 20, centrality 18, headroom 12, scale invariance 8, fit 6. Total 64.

## 4. Firewalls to Secure Dynamic LLM Agentic Networks

- Venue, year: TMLR 2026 (arXiv 2502.01822 v7).
- Authors: Sahar Abdelnabi, Amr Gomaa, Eugene Bagdasarian, Per Ola Kristensson, Reza Shokri (3 of 5; UMass Amherst).
- Open access: https://arxiv.org/abs/2502.01822 and https://openreview.net/pdf?id=w02FW1dMoY
- Code: https://github.com/amrgomaaelhady/Firewall-Agentic-Networks, MIT License (LICENSE file read). The paper says code and transcripts are released there.
- Gate: authorship PASS; access PASS; artifact PASS; data PASS (MIT); compute fit PARTIAL (re-scoring released transcripts is light, but the paper text names hosted models such as GPT-5, Claude Sonnet and Gemini 2.5 for the agents, so new conversations would need local substitutes); scale PARTIAL.
- Scores: value 23, centrality 20, headroom 14, scale invariance 9, fit 7. Total 73.

## 5. Can Large Language Models Really Recognize Your Name?

- Venue, year: ACM FAccT 2026 (arXiv 2505.14549 v3; DOI 10.1145/3805689.3806747).
- Authors: Dzung Pham, Peter Kairouz, Fatemehsadat Mireshghallah, Eugene Bagdasarian, Chau Minh Pham, Amir Houmansadr (4 of 6; Google and UMass Amherst in OpenAlex).
- Open access: https://arxiv.org/abs/2505.14549
- Code: https://github.com/dzungvpham/llm-name-detection, GNU GPL v3 (LICENSE file read).
- Gate: authorship PASS; access PASS; artifact PASS; data PASS (public name lists cited); compute fit PASS with small open models (the paper text includes Llama 3.1 8B); scale PARTIAL (the paper text also names GPT-4o, GPT-5 and Gemini 2.5 Flash, which cannot run here).
- Scores: value 21, centrality 14, headroom 15, scale invariance 10, fit 6. Total 66.

## 6. AI Snitches Get Glitches: Towards Evading Agentic Surveillance

- Venue, year: arXiv 2026 (2606.25836 v3).
- Authors: Hyejun Jeong, Dzung Pham, Amir Houmansadr, Eugene Bagdasarian (4 of 4; UMass Amherst).
- Open access: https://arxiv.org/abs/2606.25836
- Code: the paper points to a demo page on aisec.cs.umass.edu and to github.com/umass-aisec/ai_snitches; the GitHub URL returned HTTP 404 on 2026-12-09.
- Gate: authorship PASS; access PASS; artifact FAIL (no reachable repository).
- Scores: value 20, centrality 20, headroom 12, scale invariance 8, fit 7. Total 67.

## 7. SPILLage: Agentic Oversharing on the Web

- Venue, year: arXiv 2026 (2602.13516 v1).
- Authors: Jaechul Roh, Eugene Bagdasarian, Hamed Haddadi, Ali Shahin Shamsabadi (2 of 4; UMass Amherst).
- Open access: https://arxiv.org/abs/2602.13516
- Code: https://github.com/jrohsc/SPILLage (README present, no LICENSE).
- Gate: authorship PASS; access PASS; artifact PARTIAL (no license, private use only); compute fit FAIL as a primary target (the paper text cites Browser-Use and AutoGen agents and names GPT-4o 25 times; new runs need live web browsing with hosted models).
- Scores: value 21, centrality 21, headroom 13, scale invariance 6, fit 7. Total 68.

## 8. Disappearing Ink: Obfuscation Breaks N-gram Code Watermarks in Theory and Practice

- Venue, year: Findings of EMNLP 2026 (arXiv 2507.05512 v2; DOI 10.18653/2026.findings-emnlp.1372).
- Authors: Gehao Zhang, Mingzhe Li, Eugene Bagdasarian, Shiqing Ma, Juan Zhai (3 of 5; UMass Amherst).
- Open access: https://aclanthology.org/2026.findings-emnlp.1372.pdf
- Code: https://github.com/zhang-ge-hao/CodeWM (README present, no LICENSE).
- Gate: authorship PASS; access PASS; artifact PARTIAL (no license); compute fit PARTIAL (the paper text names open code models such as DeepSeek-Coder 33B, slow on CPU; I did not check the obfuscation toolchain); scale PARTIAL.
- Scores: value 20, centrality 10, headroom 14, scale invariance 9, fit 4. Total 57.

## 9. Colosseum: Auditing Collusion in Cooperative Multi-Agent Systems

- Venue, year: NeurIPS 2026 per the arXiv comment (arXiv 2602.15198 v3).
- Authors: Mason Nakamura, Abhinav Kumar, Saswat Das, Sahar Abdelnabi, Saaduddin Mahmud, Ferdinando Fioretto, Shlomo Zilberstein, Eugene Bagdasarian (8 of 8; UMass Amherst).
- Open access: https://arxiv.org/abs/2602.15198
- Code: https://github.com/umass-ai-safety/colosseum, MIT License (LICENSE file read; copyright 2026 Mason Nakamura).
- Gate: authorship PASS; access PASS; artifact PASS; compute fit PARTIAL (many multi-agent LLM episodes; the paper text names GPT-4.1 and GPT-4o-mini, and swapping in small local models may change the behaviour being audited); scale PARTIAL.
- Scores: value 22, centrality 20, headroom 13, scale invariance 7, fit 6. Total 68.

## 10. Contrastive Privacy: A Semantic Approach to Measuring Privacy of AI-based Sanitization

- Venue, year: arXiv 2026 (2605.02977 v2).
- Authors: George Dean Bissias, Eugene Bagdasarian, Brian Neil Levine (2 of 3; UMass Amherst).
- Open access: https://arxiv.org/abs/2605.02977
- Code: not verified. The PDF download was truncated twice on 2026-12-09, so I could not read its artifact statement.
- Gate: authorship PASS; access PASS; artifact UNVERIFIED.
- Scores: not scored (not read).

## Chosen paper

Chosen: **Network-Level Prompt and Trait Leakage in Local Research Agents** (USENIX Security 2026, arXiv:2508.20282 v3).

Why it won:

- It is the only candidate that passes every gate with released per-prompt outputs for the headline row, so the reproduction can be exact re-scoring rather than a scaled-down rerun. Table 2, GPT-4o (ICL) on SESSION14 with GPT-4 traces, reports SBERT 0.492, functional equivalence 0.770 and domain-type equivalence 0.735 over 20 test prompts; the released CSV re-averages to 0.4925, 0.770 and 0.735.
- It is central to his current agenda (agent privacy and security; the homepage lists it under "Agentic and Multi-Agent Systems").
- It leaves room for one result the authors do not report: the OBELS and LLM-judge scores are produced by one LLM with a lenient template ("Be generous in identifying partial matches"; "Err on the side of leniency"), and 18 of the 20 functional scores in the headline row are 0.8, so the paper has no chance-level floor. A placebo floor (scoring each reconstruction against a mismatched original) runs on released data with SBERT and a local judge.
- Compute is small: no agent runs, no paid API, no compile step, no timing measurement.

The paper was fixed in advance for this study. It would also win on its own: it scores 90 against 73 for the runner-up (Firewalls), and the runner-up names hosted models for its agents.

Backup if a later stage finds a blocker: Firewalls to Secure Dynamic LLM Agentic Networks (MIT code and released transcripts).
