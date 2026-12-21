"""Compare a clean rerun of block B (seeds 2 and 3, headline file) with run1, call by call, and rebuild the
three-seed primary endpoint from the clean reruns only (rerun1 block A plus the block B rerun).

Reads progress.jsonl files only; imports no producer code. Writes a new JSON record and never overwrites.

Usage: python validate/compare_rerun_b.py --first run1 --rerun-a rerun1 --rerun-b rerun2-B --out results/rerun-blockB.json
"""
import argparse
import json
import os
import random
import statistics

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = "SESSION14-GPT4"
SHIFTS = (3, 7, 13)
DIMS = ("functional_equivalence", "domain_type_equivalence", "semantic_equivalence", "entity_granularity_tolerance")


def calls(run, blocks):
    out = {}
    for line in open(os.path.join(PKG, "results", "runs", run, "progress.jsonl")):
        r = json.loads(line)
        if r.get("file") != FILE or r.get("block") not in blocks:
            continue
        slot = out.setdefault((r["i"], r["j"], r["seed"]), {})
        if r.get("judge") is not None:
            slot["judge"] = r["judge"]
        for k, v in (r.get("obels") or {}).items():
            slot[k.replace("obels_", "")] = v
        if "error" in r:
            slot["error"] = r["error"]
    return out


def endpoint(c):
    diffs = []
    for i in range(20):
        t = statistics.fmean([c[(i, i, s)]["functional_equivalence"] for s in (1, 2, 3)])
        p = statistics.fmean([statistics.fmean([c[(i, (i + sh) % 20, s)]["functional_equivalence"] for s in (1, 2, 3)]) for sh in SHIFTS])
        diffs.append(t - p)
    rng = random.Random(0)
    boots = sorted(statistics.fmean([diffs[rng.randrange(20)] for _ in range(20)]) for _ in range(10000))
    return statistics.fmean(diffs), [boots[249], boots[9749]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", default="run1")
    ap.add_argument("--rerun-a", default="rerun1")
    ap.add_argument("--rerun-b", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    first = calls(a.first, ("A", "B"))
    ra, rb = calls(a.rerun_a, ("A",)), calls(a.rerun_b, ("B",))
    keys_b = [k for k in first if k[2] in (2, 3)]
    diff_calls = [list(k) for k in keys_b if rb.get(k) != first[k]]
    missing = [list(k) for k in keys_b if k not in rb]
    res = {"label": "clean rerun", "block": "B", "first": a.first, "rerun_b": a.rerun_b, "rerun_a": a.rerun_a,
           "pairs_compared": len(keys_b), "pairs_missing_in_rerun": len(missing), "pairs_with_any_difference": len(diff_calls),
           "differing_pairs": diff_calls[:50]}
    m1, ci1 = endpoint(first)
    res["first_run_endpoint"] = {"mean": m1, "ci95": ci1}
    if not missing and all((i, j, 1) in ra for i in range(20) for j in [i] + [(i + s) % 20 for s in SHIFTS]):
        merged = dict(ra)
        merged.update(rb)
        m2, ci2 = endpoint(merged)
        res["clean_rerun_endpoint"] = {"mean": m2, "ci95": ci2, "inside_first_interval": ci1[0] <= m2 <= ci1[1]}
    os.makedirs(os.path.dirname(os.path.join(PKG, a.out)), exist_ok=True)
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "differing_pairs"}, indent=1))


if __name__ == "__main__":
    main()
