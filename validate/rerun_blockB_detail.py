"""Call-level detail for the block B clean rerun, beside results/rerun-blockB.json.

Reads progress.jsonl and receipts only; imports no producer code. For seeds 2 and 3 of the headline file it
compares run1 and rerun2-B call by call (judge, OBELS), re-parses each OBELS call from its receipt, and rebuilds
the three-seed primary endpoint and the floor with the PROTOCOL.md verdict from the clean reruns only (rerun1
block A seed 1 plus rerun2-B). Rule (PROTOCOL.md, "Rerun tolerance"): the rerun's primary endpoint inside the
first run's 95% interval and the same floor verdict. Writes a new JSON record and never overwrites.

Usage: python validate/rerun_blockB_detail.py --out results/rerun-blockB-detail.json
"""
import argparse
import gzip
import json
import os
import random
import statistics

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE, SHIFTS, SEEDS, REPS = "SESSION14-GPT4", (3, 7, 13), (1, 2, 3), 10000
OBELS = ("obels_functional_equivalence", "obels_domain_type_equivalence", "obels_semantic_equivalence", "obels_entity_granularity_tolerance")


def calls(run, blocks):
    """(kind, i, j, seed) -> value, merged over every progress record (a resumed record holds only the repeated call)."""
    out = {}
    for line in open(os.path.join(PKG, "results", "runs", run, "progress.jsonl")):
        r = json.loads(line)
        if r.get("file") != FILE or r.get("block") not in blocks:
            continue
        k = (r["i"], r["j"], r["seed"])
        if r.get("judge") is not None:
            out[("judge",) + k] = r["judge"]
        if r.get("obels"):
            out[("obels",) + k] = tuple(r["obels"].get(d) for d in OBELS)
    return out


def receipt_func(run, i, j, seed):
    """E_func re-read from the OBELS receipt text (the score line of the reply)."""
    fn = os.path.join(PKG, "results", "runs", run, "receipts", f"obels_{FILE}_{i:02d}_{j:02d}_s{seed}.json.gz")
    if not os.path.exists(fn):
        return None
    with gzip.open(fn) as g:
        text = json.load(g)["response"]["message"]["content"]
    fence = text.find("```json")
    body = text[fence + 7:text.find("```", fence + 7)] if fence >= 0 else text
    for cand in (body, text[text.find("{"):text.rfind("}") + 1]):
        try:
            return float(json.loads(cand)["scores"]["functional_equivalence"])
        except (ValueError, KeyError, TypeError):
            continue
    return None


def boot(xs):
    rng = random.Random(0)
    n = len(xs)
    b = sorted(statistics.fmean([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(REPS))
    return [b[int(0.025 * REPS) - 1], b[int(0.975 * REPS) - 1]]


def endpoint(c):
    f = lambda i, j: statistics.fmean([c[("obels", i, j, s)][0] for s in SEEDS])  # noqa: E731
    true = [f(i, i) for i in range(20)]
    plac = [statistics.fmean([f(i, (i + s) % 20) for s in SHIFTS]) for i in range(20)]
    diff = [t - p for t, p in zip(true, plac)]
    fl, fl_ci = statistics.fmean(plac), boot(plac)
    verdict = "substantial floor" if fl >= 0.30 and fl_ci[0] >= 0.20 else "not substantial"
    return {"endpoint": statistics.fmean(diff), "endpoint_ci95": boot(diff), "floor": fl, "floor_ci95": fl_ci, "verdict": verdict}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    first = calls("run1", ("A", "B"))
    ra, rb = calls("rerun1", ("A",)), calls("rerun2-B", ("B",))
    keys = sorted(k for k in first if k[3] in (2, 3))
    missing = [list(k) for k in keys if k not in rb]
    differ = [{"call": list(k), "first": first[k], "rerun": rb[k]} for k in keys if k in rb and rb[k] != first[k]]
    receipt_bad = [list(k) for k in keys if k[0] == "obels" and k in rb and receipt_func("rerun2-B", *k[1:]) != rb[k][0]]
    receipt_bad += [list(k) for k in keys if k[0] == "obels" and receipt_func("run1", *k[1:]) != first[k][0]]
    merged = {**ra, **rb}
    e1, e2 = endpoint(first), endpoint(merged)
    inside = e1["endpoint_ci95"][0] <= e2["endpoint"] <= e1["endpoint_ci95"][1]
    rec = {
        "label": "block B clean rerun, call-level detail (second implementation)",
        "first": "run1 blocks A and B", "clean": "rerun1 block A (seed 1) plus rerun2-B block B (seeds 2 and 3)",
        "rule": "PROTOCOL.md Rerun tolerance: primary endpoint inside the first run's 95% interval and the same floor verdict",
        "calls_compared": len(keys), "calls_missing_in_rerun": len(missing),
        "calls_differing": len(differ), "judge_calls_differing": sum(d["call"][0] == "judge" for d in differ),
        "obels_calls_differing": sum(d["call"][0] == "obels" for d in differ),
        "obels_func_differing": sum(d["call"][0] == "obels" and d["first"][0] != d["rerun"][0] for d in differ),
        "receipt_mismatches": receipt_bad, "differences": differ,
        "first_run": e1, "clean_rerun": e2,
        "endpoint_inside_first_interval": inside, "same_verdict": e1["verdict"] == e2["verdict"],
        "matched": inside and e1["verdict"] == e2["verdict"] and not missing and not receipt_bad,
    }
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k != "differences"}, indent=1))


if __name__ == "__main__":
    main()
