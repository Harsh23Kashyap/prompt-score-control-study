"""Second implementation of the pooled six-file view (block C) and per-file floors.

Reads progress.jsonl, sbert.json and the released CSVs through validate_floor.load (no producer
module is imported). For every file and dimension it rebuilds the per-prompt true minus mean
wrong-trace score over the kept partners (seeds 1 to 3 on the primary file when block B is
complete, seed 1 elsewhere), pools the six files clustered by prompt text, bootstraps clusters
(10,000 resamples) and compares the means with analysis-<n>.json. A planted score change must
make the comparison fail.

Usage:
  python validate/validate_pooled.py --run-id run1 --out results/pooled-validation.json
"""
import argparse
import copy
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_floor import FILES, PRIMARY, OBELS, PKG, load  # noqa: E402

DIMS = ["func", "dom", "sem", "ent", "judge"]


def score(rec, dim):
    return rec["judge"] if dim == "judge" else rec["obels"]["obels_" + OBELS[dim]]


def per_file(prog, sb, name, dim, seeds):
    kept = {int(k): v for k, v in sb[name]["kept_partners"].items()}
    by = {}
    for r in prog:
        if r["file"] == name and r["seed"] in seeds:
            by.setdefault((r["i"], r["j"]), []).append(score(r, dim))
    out = []
    for i, parts in sorted(kept.items()):
        if (i, i) not in by or not parts or any((i, j) not in by for j in parts):
            continue
        t = np.mean(by[(i, i)])
        p = np.mean([np.mean(by[(i, j)]) for j in parts])
        out.append((i, t, p))
    return out


def cluster_boot(clusters, reps=10000, seed=0):
    rng = np.random.default_rng(seed)
    k = len(clusters)
    sums = np.array([sum(c) for c in clusters])
    ns = np.array([len(c) for c in clusters])
    idx = rng.integers(0, k, size=(reps, k))
    stats = sums[idx].sum(1) / ns[idx].sum(1)
    return float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def boot(x, reps=10000, seed=0):
    x = np.asarray(x)
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), size=(reps, len(x)))].mean(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def compute(d, seeds_primary):
    prog = [r for r in d["progress"] if r.get("block") in ("A", "B", "C")]
    res = {"pooled": {}, "per_file": {}}
    for dim in DIMS:
        by_prompt = {}
        for name in FILES:
            rows = d["rows"][name]
            seeds = seeds_primary if name == PRIMARY else [1]
            trip = per_file(prog, d["sbert"], name, dim, seeds)
            diffs = [t - p for _, t, p in trip]
            if trip:
                lo, hi = boot(diffs)
                flo, fhi = boot([p for _, _, p in trip])
                res["per_file"].setdefault(name, {})[dim] = {
                    "n": len(trip), "true_mean": float(np.mean([t for _, t, _ in trip])),
                    "floor": float(np.mean([p for _, _, p in trip])), "floor_ci95": [flo, fhi],
                    "diff": float(np.mean(diffs)), "diff_ci95": [lo, hi]}
            for i, t, p in trip:
                by_prompt.setdefault(rows[i]["prompts"].strip(), []).append(t - p)
        clusters = list(by_prompt.values())
        if clusters:
            flat = [x for c in clusters for x in c]
            lo, hi = cluster_boot(clusters)
            res["pooled"][dim] = {"mean": float(np.mean(flat)), "ci95": [lo, hi],
                                  "pairs": len(flat), "clusters": len(clusters)}
    return res


def compare(res, an):
    bad = []
    for dim in DIMS:
        a, r = an.get("pooled", {}).get(dim), res["pooled"].get(dim)
        if a is None or r is None:
            bad.append(f"{dim}: missing")
            continue
        if abs(a["mean"] - r["mean"]) > 1e-9 or a["pairs"] != r["pairs"] or a["clusters"] != r["clusters"]:
            bad.append(f"{dim}: mean or counts")
        if any(abs(x - y) > 0.02 for x, y in zip(a["ci95"], r["ci95"])):
            bad.append(f"{dim}: interval")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    d = load(args.run_id)
    run = os.path.join(PKG, "results", "runs", args.run_id)
    analysis = sorted((f for f in os.listdir(run) if f.startswith("analysis-")),
                      key=lambda f: int(f.split("-")[1].split(".")[0]))[-1]
    an = json.load(open(os.path.join(run, analysis)))
    seeds = an.get("primary_seeds_used", [1])
    res = compute(d, seeds)
    bad = compare(res, an)
    planted = copy.deepcopy(d)
    for r in planted["progress"]:
        if r.get("block") == "C" and r["kind"] == "true":
            r["obels"]["obels_functional_equivalence"] = 0.0
            break
    rejected = bool(compare(compute(planted, seeds), an))
    out = {"validator": "validate/validate_pooled.py", "run_id": args.run_id, "analysis_file": analysis,
           "primary_seeds_used": seeds, "passed": not bad and rejected, "failed": bad,
           "planted_change_rejected": rejected,
           "corruption_tests": [{"name": "score change: one block C true-pair E_func set to 0.0", "rejected": rejected}],
           **res}
    with open(args.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"passed": out["passed"], "failed": bad, "planted_change_rejected": rejected}))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
