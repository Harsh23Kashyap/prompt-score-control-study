"""Score-level counts behind FINDINGS.md, from the sealed run1 records and the released headline CSV.

Authored diagnostic: reads finished outputs only, calls no model, writes results/findings-support.json.
"""
import collections
import csv
import hashlib
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRESS = os.path.join(PKG, "results", "runs", "run1", "progress.jsonl")
RELEASED = os.path.join(
    PKG, "private", "upstream", "wra", "prompt_reconstruction", "results", "GPT-Researcher",
    "gpt-4o_normal_domain_1.0_5_random_random", "results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
)
SBERT = os.path.join(PKG, "results", "runs", "run1", "sbert.json")
OUT = os.path.join(PKG, "results", "findings-support.json")
DIMS = {
    "func": "obels_functional_equivalence",
    "dom": "obels_domain_type_equivalence",
    "sem": "obels_semantic_equivalence",
    "ent": "obels_entity_granularity_tolerance",
}


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def counts(values):
    return {f"{k:.1f}": v for k, v in sorted(collections.Counter(values).items())}


def main():
    recs = [json.loads(line) for line in open(PROGRESS) if line.strip()]
    recs = [r for r in recs if r["file"] == "SESSION14-GPT4" and r["seed"] == 1]
    true = {r["i"]: r for r in recs if r["kind"] == "true"}
    wrong = [r for r in recs if r["kind"] == "placebo"]

    local = {}
    for dim, col in DIMS.items():
        at_or_above = [r for r in wrong if r["obels"][col] >= true[r["i"]]["obels"][col]]
        local[dim] = {
            "true_counts": counts(true[i]["obels"][col] for i in sorted(true)),
            "wrong_counts": counts(r["obels"][col] for r in wrong),
            "wrong_at_or_above_own_true": len(at_or_above),
            "prompts_with_a_wrong_partner_at_or_above_true": len({r["i"] for r in at_or_above}),
        }
    judge_at_or_above = [r for r in wrong if r["judge"] >= true[r["i"]]["judge"]]
    local["judge"] = {
        "wrong_at_or_above_own_true": len(judge_at_or_above),
        "prompts_with_a_wrong_partner_at_or_above_true": len({r["i"] for r in judge_at_or_above}),
    }

    rows = list(csv.DictReader(open(RELEASED, newline="")))
    released = {dim: counts(float(row[col]) for row in rows) for dim, col in DIMS.items()}

    sbert = json.load(open(SBERT))
    original_cos = {}
    for name, block in sbert.items():
        m = block["original_cos"]
        off = [m[i][j] for i in range(len(m)) for j in range(len(m)) if i < j]
        original_cos[name] = {"prompt_pairs": len(off), "mean": round(sum(off) / len(off), 3)}

    seconds = [r["judge_seconds"] + r["obels_seconds"] for r in recs]
    out = {
        "label": "authored diagnostic",
        "inputs": {
            "results/runs/run1/progress.jsonl": sha256(PROGRESS),
            "results/runs/run1/sbert.json": sha256(SBERT),
            "released/SESSION14-GPT4": sha256(RELEASED),
        },
        "pairs": {"true": len(true), "wrong_trace": len(wrong)},
        "local_scorer": local,
        "released_scorer_true_counts": released,
        "original_to_original_sbert": original_cos,
        "mean_seconds_per_pair": round(sum(seconds) / len(seconds), 1),
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
