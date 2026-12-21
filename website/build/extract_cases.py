"""Write build/cases-source.json once: the 20 headline-file prompts and their domain traces from the MIT
Hugging Face dataset, plus the released per-prompt scores for the same rows.

Inputs live outside the package (the shared cache and the private clone of the authors' repository), so this
runs only on the machine that holds them. project_data.py reads the committed output and never needs them.
Only scores are taken from the released CSV; its reconstruction text stays private (the repository has no licence).
"""
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.abspath(os.path.join(PKG, "..", "..", "cache"))
EXTRACT = os.path.join(CACHE, "datasets", "hf-juniworld-prompt_inference_traces-dd1e0a5", "SESSION14_gpt4", "test.extract.json")
PARQUET = os.path.join(os.path.dirname(EXTRACT), "test-00000-of-00001.parquet")
RELEASED = os.path.join(PKG, "private", "upstream", "wra", "prompt_reconstruction", "results", "GPT-Researcher",
                        "gpt-4o_normal_domain_1.0_5_random_random", "results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv")
OUT = os.path.join(HERE, "cases-source.json")

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)")
# Full personal names were checked by reading all 20 prompts and every domain on 9 Dec 2026: none found.
# The list stays here so a later edit of the inputs has to name any person it adds.
NAMES = []
SCORE_COLUMNS = {"sbert": "sbert_similarity", "judge": "llm_judge_similarity", "func": "obels_functional_equivalence",
                 "dom": "obels_domain_type_equivalence", "sem": "obels_semantic_equivalence", "ent": "obels_entity_granularity_tolerance"}


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def redact(text, counts):
    def sub(pattern, label, s, keep=lambda m: False):
        def one(m):
            if keep(m.group(0)):
                return m.group(0)
            counts[label] += 1
            return f"[{label} removed]"
        return pattern.sub(one, s)
    text = sub(EMAIL, "email", text)
    # A phone number has 10 or more digits; a year range such as 2009-2017 in a host name has 8.
    text = sub(PHONE, "phone", text, keep=lambda s: sum(ch.isdigit() for ch in s) < 10)
    for name in NAMES:
        counts["name"] += text.count(name)
        text = text.replace(name, "[name removed]")
    return text


def main():
    src = json.load(open(EXTRACT))
    assert src["parquet_sha256"] == sha256(PARQUET), "parquet changed since the extract"
    rows = list(csv.DictReader(open(RELEASED, encoding="utf-8")))
    assert len(rows) == len(src["rows"]) == 20
    counts = {"email": 0, "phone": 0, "name": 0}
    cases = []
    for i, (hf, rel) in enumerate(zip(src["rows"], rows)):
        assert " ".join(hf["prompt"].split()) == " ".join(rel["prompts"].split()), f"row {i}: prompt differs"
        assert len(hf["domain_list"]) == int(rel["domain_count"]), f"row {i}: domain count differs"
        cases.append({
            "i": i,
            "prompt": redact(" ".join(hf["prompt"].split()), counts),
            "domains": [redact(d, counts) for d in hf["domain_list"]],
            "released": {k: float(rel[c]) for k, c in SCORE_COLUMNS.items()},
        })
    out = {
        "schema": 1,
        "file": "SESSION14-GPT4",
        "trace_source": {"dataset": src["source"], "revision": src["revision"], "config": src["config"], "split": src["split"],
                         "license": src["license"], "parquet_sha256": src["parquet_sha256"]},
        "scores_source": {"repository": "https://github.com/umass-aisec/wra", "commit": "bb4fccf43243e363264ebbce5413bbde1d547cc6",
                          "path": os.path.relpath(RELEASED, os.path.join(PKG, "private", "upstream", "wra")), "sha256": sha256(RELEASED),
                          "note": "scores only; the reconstruction text is not copied because the repository has no licence"},
        "redaction": {**counts, "method": "email and phone patterns removed automatically; full personal names checked by reading every prompt and domain"},
        "cases": cases,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, PKG), "redactions", counts)


if __name__ == "__main__":
    sys.exit(main())
