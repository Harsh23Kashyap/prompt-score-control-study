# Sources

All accessed 2026-12-09.

## Paper

- Jeong, Teymoorianfard, Kumar, Houmansadr, Bagdasarian. "Network-Level Prompt and Trait Leakage in Local Research Agents." USENIX Security 2026.
  - arXiv abstract and PDF: https://arxiv.org/abs/2508.20282v3 (version 3, 15 Jan 2026), PDF sha256 84252dd262b37be04276cea5f2efed5745039a559c5e8eae86f6c86f97fe6ddc, 20 pages. License: arXiv non-exclusive distribution (not reusable beyond quotation).
  - arXiv LaTeX source bundle: https://arxiv.org/e-print/2508.20282 (main.tex, figures/, references.bib). Used to read the full text, including commented-out prompt templates.
  - USENIX open-access PDF (listed by OpenAlex): https://www.usenix.org/system/files/usenixsecurity26-jeong.pdf. Not downloaded; the arXiv v3 PDF was read.
  - Used for: method, evaluation, limitations and every reported number.

## Code and released outputs

- https://github.com/umass-aisec/wra, commit bb4fccf43243e363264ebbce5413bbde1d547cc6 (18 Dec 2025). License: none (no LICENSE file). Kept in private/ for reading and re-scoring only; nothing from it is copied into public files.
  - Read: prompt_reconstruction/src (eval.py, main.py, utils/utils_eval.py, utils/utils.py, utils/utils_model.py, utils/utils_ICL_prompt.py, configs/*.json) and README.md.
  - Released outputs used: prompt_reconstruction/results/GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/ (two per-prompt CSVs with 20 rows each, folder_averages.json, summary_results.csv).

## Data

- Hugging Face dataset juniworld/prompt_inference_traces, revision dd1e0a53fa1bf85edc28efe505d3ae8301beaa56 (last modified 2025-10-14). License: MIT (dataset card). Holds train and test parquet files for SESSION14, FEDWEB13 and DD16 with GPT-4 and local agent backbones. Metadata read; files not yet downloaded.
- TREC Session 2014 topics, the origin of the SESSION14 prompts: https://trec.nist.gov/data/session2014.html (cited by the paper; not downloaded).

## Models named for later stages

- sentence-transformers/all-MiniLM-L6-v2 (the paper's SBERT model): https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, license apache-2.0 (model card metadata), safetensors weights available. Not yet downloaded.

## Candidate papers (selection only)

- OpenAlex works for ORCID 0000-0002-7994-6469 from 2023-01-01: https://api.openalex.org/works?filter=author.orcid:0000-0002-7994-6469,from_publication_date:2023-01-01 (author lists, affiliations, DOIs).
- arXiv API metadata (titles, versions, comments with code links): https://export.arxiv.org/api/query
- arXiv PDFs 2509.01619, 2502.01822, 2505.14549, 2606.25836, 2602.13516, 2507.05512, 2602.15198 (grepped for code links and model names). PDFs 2502.02542 and 2605.02977 arrived truncated and could not be read.
- LICENSE files read through raw.githubusercontent.com: amrgomaaelhady/Firewall-Agentic-Networks (MIT), umass-ai-safety/colosseum (MIT), dzungvpham/llm-name-detection (GPL-3.0). No LICENSE found: umass-aisec/wra, jrohsc/SPILLage, zhang-ge-hao/CodeWM, akumar2709/OVERTHINK_public. HTTP 404 for the repository: umass-aisec/throttlingweb-agent, umass-aisec/ai_snitches.

## Professor and course pages

- Homepage: https://people.cs.umass.edu/~eugene/ (title, lab roles, teaching list).
- CICS directory: https://www.cics.umass.edu/about/directory/eugene-bagdasarian (title, department).
- UMass AI Security Lab: https://aisec.cs.umass.edu
- COMPSCI 684 course site: https://cs684-umass.github.io/ (Fall 2026 schedule, instructor, prerequisites).
