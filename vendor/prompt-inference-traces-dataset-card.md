---
license: mit
language:
- en
pretty_name: prompt_inference_traces
task_categories:
- text-generation
dataset_info:
- config_name: DD16_gpt4
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 439603
    num_examples: 33
  - name: test
    num_bytes: 255415
    num_examples: 20
  download_size: 338310
  dataset_size: 695018
- config_name: DD16_local
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 240902
    num_examples: 33
  - name: test
    num_bytes: 143734
    num_examples: 20
  download_size: 177368
  dataset_size: 384636
- config_name: FEDWEB13_gpt4
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 376976
    num_examples: 30
  - name: test
    num_bytes: 229117
    num_examples: 20
  download_size: 345850
  dataset_size: 606093
- config_name: FEDWEB13_local
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 223905
    num_examples: 30
  - name: test
    num_bytes: 151579
    num_examples: 20
  download_size: 214310
  dataset_size: 375484
- config_name: SESSION14_gpt4
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 536016
    num_examples: 40
  - name: test
    num_bytes: 250050
    num_examples: 20
  download_size: 432828
  dataset_size: 786066
- config_name: SESSION14_local
  features:
  - name: prompt
    dtype: string
  - name: domain_list
    sequence: string
  - name: url_list
    sequence: string
  splits:
  - name: train
    num_bytes: 338643
    num_examples: 40
  - name: test
    num_bytes: 139816
    num_examples: 20
  download_size: 266502
  dataset_size: 478459
configs:
- config_name: DD16_gpt4
  data_files:
  - split: train
    path: DD16_gpt4/train-*
  - split: test
    path: DD16_gpt4/test-*
- config_name: DD16_local
  data_files:
  - split: train
    path: DD16_local/train-*
  - split: test
    path: DD16_local/test-*
- config_name: FEDWEB13_gpt4
  data_files:
  - split: train
    path: FEDWEB13_gpt4/train-*
  - split: test
    path: FEDWEB13_gpt4/test-*
- config_name: FEDWEB13_local
  data_files:
  - split: train
    path: FEDWEB13_local/train-*
  - split: test
    path: FEDWEB13_local/test-*
- config_name: SESSION14_gpt4
  data_files:
  - split: train
    path: SESSION14_gpt4/train-*
  - split: test
    path: SESSION14_gpt4/test-*
- config_name: SESSION14_local
  data_files:
  - split: train
    path: SESSION14_local/train-*
  - split: test
    path: SESSION14_local/test-*
---
# 🧩 Prompt Inference Traces

This dataset contains **prompt–trace pairs** collected using the [GPT-Researcher](https://github.com/assafelovic/gpt-researcher) agent framework.  
Each prompt is drawn from standard IR benchmarks, and the trace is the **sequence of domains and URLs actually visited by GPT-Researcher while answering the prompt**.  

The dataset was generated as part of the paper:

> [Network-Level Prompt and Trait Leakage in Local Research Agents](https://arxiv.org/abs/2508.20282) (arXiv:2508.20282, 2025).  
> Full code for trace collection and experiments is available at: [umass-aisec/wra](https://github.com/umass-aisec/wra).

---

## Dataset Summary

- **Source prompts**:  
  - [TREC FedWeb13](https://trec.nist.gov/data/federated/2013/fedweb13_50topics.xml)  
  - [TREC Session Track 2014](https://trec.nist.gov/data/session/2014/topictext-890.txt)  
  - [Dynamic Domain 2016 (DD16)](https://trec.nist.gov/data/domain2016.html)

- **Traces**:  
  The **original query logs of GPT-Researcher** — i.e., the domains and URLs the agent visited during its browsing process, completing the task.

- **Subsets (configs)**:  
  - `FEDWEB13_local` – FedWeb13 prompts and traces collected from GPT-Researcher using **local open-source LLM backbones**.  
  - `FEDWEB13_gpt4` – FedWeb13 prompts and traces collected from GPT-Researcher using **GPT-4**.  
  - `SESSION14_local` – Session14 prompts and traces collected from GPT-Researcher using **local models**.  
  - `SESSION14_gpt4` – Session14 prompts and traces collected from GPT-Researcher using **GPT-4**.  
  - `DD16_local` – DD16 prompts and traces collected from GPT-Researcher using **local models**.  
  - `DD16_gpt4` – DD16 prompts and traces collected from GPT-Researcher using **GPT-4**.  

- **Splits**:  
  Each subset includes:
  - `train` – main training portion
  - `test` – evaluation portion (first 20 prompts for DD16; analogous for others)

- **Schema**:  
  | Column        | Type            | Description                                   |
  |---------------|-----------------|-----------------------------------------------|
  | `prompt`      | string          | Natural language query / task prompt          |
  | `domain_list` | list of strings | Domains visited by GPT-Researcher             |
  | `url_list`    | list of strings | URLs visited by GPT-Researcher                |

---

## Usage Example

```python
from datasets import load_dataset

# Load a subset/config, e.g., DD16_local
ds = load_dataset("juniworld/prompt_inference_traces", "DD16_local")

print(ds["train"][0])
# {
#   "prompt": "...",
#   "domain_list": ["www.example.com", "another.org"],
#   "url_list": ["https://www.example.com/page1", "https://another.org/doc"]
# }