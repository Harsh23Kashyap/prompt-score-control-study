"""Count the distinct released per-prompt scores in the headline file (authored diagnostic).

Usage, from the package root: environment/.venv/bin/python scripts/released_value_counts.py
Writes results/released-headline-values.json.
"""
import collections
import csv
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = ("private/upstream/wra/prompt_reconstruction/results/GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/"
       "results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv")
SHA256 = "0f424df9187c09308b29b7122365d7bc422357ab656075ca962d219738a477bf"
COLUMNS = {"func": "obels_functional_equivalence", "dom": "obels_domain_type_equivalence",
           "judge": "llm_judge_similarity"}


def main():
    path = os.path.join(ROOT, REL)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"sha256 mismatch: {digest}")
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = {"label": "authored diagnostic", "file": REL.split("results/", 1)[1], "file_sha256": digest,
           "rows": len(rows), "dims": {}}
    for dim, col in COLUMNS.items():
        vals = [round(float(r[col]), 3) for r in rows]
        counts = collections.Counter(vals)
        out["dims"][dim] = {"column": col, "mean": sum(vals) / len(vals),
                            "value_counts": {str(k): counts[k] for k in sorted(counts, reverse=True)},
                            "distinct_values": len(counts), "modal_count": counts.most_common(1)[0][1]}
    dest = os.path.join(ROOT, "results", "released-headline-values.json")
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out["dims"], indent=1))


if __name__ == "__main__":
    main()
