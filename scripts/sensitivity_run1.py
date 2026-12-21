"""Sensitivity checks on run1 (AMENDMENT-2, part B). Written after run1's results were seen: every number here is a
sensitivity check on the sealed primary endpoint, not a new endpoint. Writes results/sensitivity-run1.json (never overwrites).

Usage: python scripts/sensitivity_run1.py [--run-id run1] [--out results/sensitivity-run1.json]

1. Per-shift estimates (3, 7, 13) of the primary E_func difference and floor, seeds 1 to 3.
2. Dyadic leave-one-prompt-out jackknife: prompt k is removed both as an original prompt and as a wrong-trace
   reconstruction partner; 95% interval mean +/- t(0.975, n-1) * jackknife SE.
3. Exact two-sided sign test on per-prompt differences (ties dropped) and the exact sign-flip test over all 2^20 patterns.
4. Count reconciliation per file: planned, scored, excluded by the near-topic rule, analysed.
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import floor  # noqa: E402
from prt import integrity  # noqa: E402
from analyze_amendment2 import boot_mean, load_calls, sign_flip_exact  # noqa: E402
from run_amendment2 import refuse_unsealed_amendment  # noqa: E402

SEEDS = (1, 2, 3)


def score(calls, i, j, dim="func"):
    return floor.mean([calls.get((floor.PRIMARY_FILE, i, j, s), {}).get(dim) for s in SEEDS])


def per_prompt_diffs(calls, kept, drop=None, dim="func"):
    out = []
    for i in range(20):
        if i == drop:
            continue
        js = [j for j in kept[i] if j != drop]
        t = score(calls, i, i, dim)
        p = floor.mean([score(calls, i, j, dim) for j in js])
        if t is not None and p is not None:
            out.append((i, t, p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default="run1")
    ap.add_argument("--out", default="results/sensitivity-run1.json")
    a = ap.parse_args()
    refuse_unsealed_amendment()
    run = os.path.join(PKG, "results", "runs", a.run_id)
    calls, errors, lines = load_calls(os.path.join(run, "progress.jsonl"))
    sb = json.load(open(os.path.join(run, "sbert.json")))
    kept = {int(k): v for k, v in sb[floor.PRIMARY_FILE]["kept_partners"].items()}
    res = {"label": "sensitivity check (post hoc, after run1 results were seen)", "run_id": a.run_id, "seeds": list(SEEDS)}

    full = per_prompt_diffs(calls, kept)
    d = np.array([t - p for _, t, p in full])
    res["primary_recomputed"] = {"diff_mean": float(d.mean()), "floor_mean": float(np.mean([p for _, _, p in full])), "n": len(d)}

    shifts = {}
    for s in floor.PRIMARY_SHIFTS:
        rows = []
        for i in range(20):
            j = (i + s) % 20
            if j in kept[i]:
                rows.append((score(calls, i, i), score(calls, i, j)))
        dd = [t - p for t, p in rows]
        shifts[str(s)] = {"n": len(rows), "floor_mean": float(np.mean([p for _, p in rows])), "floor_ci95": boot_mean([p for _, p in rows]),
                          "diff_mean": float(np.mean(dd)), "diff_ci95": boot_mean(dd), "exact_sign_flip_p": sign_flip_exact(dd)}
    res["per_shift"] = shifts

    loo = []
    for k in range(20):
        rows = per_prompt_diffs(calls, kept, drop=k)
        loo.append(float(np.mean([t - p for _, t, p in rows])))
    loo = np.array(loo)
    n = len(loo)
    se = math.sqrt((n - 1) / n * float(np.sum((loo - loo.mean()) ** 2)))
    tq = float(stats.t.ppf(0.975, n - 1))
    res["dyadic_jackknife"] = {"n": n, "estimate": float(d.mean()), "jackknife_se": se, "t_quantile": tq,
                               "ci95": [float(d.mean() - tq * se), float(d.mean() + tq * se)],
                               "leave_one_out_range": [float(loo.min()), float(loo.max())],
                               "note": "prompt k removed as an original and as a wrong-trace partner"}
    loo_floor = []
    for k in range(20):
        rows = per_prompt_diffs(calls, kept, drop=k)
        loo_floor.append(float(np.mean([p for _, _, p in rows])))
    lf = np.array(loo_floor)
    fse = math.sqrt((n - 1) / n * float(np.sum((lf - lf.mean()) ** 2)))
    fm = res["primary_recomputed"]["floor_mean"]
    res["dyadic_jackknife_floor"] = {"estimate": fm, "jackknife_se": fse, "ci95": [fm - tq * fse, fm + tq * fse]}

    pos, neg = int(np.sum(d > 1e-9)), int(np.sum(d < -1e-9))
    res["exact_sign_test"] = {"positive": pos, "negative": neg, "ties": len(d) - pos - neg,
                              "p_two_sided": float(stats.binomtest(pos, pos + neg, 0.5).pvalue) if pos + neg else None}
    res["exact_sign_flip"] = {"p_two_sided": sign_flip_exact(d), "patterns": 2 ** len(d)}

    recon = {}
    for name, rel in floor.EVALUATION_FILES.items():
        nrows = len(floor.load_rows(rel))
        sh = floor.PRIMARY_SHIFTS if name == floor.PRIMARY_FILE else floor.SECONDARY_SHIFTS
        seeds = SEEDS if name == floor.PRIMARY_FILE else floor.SEEDS_SECONDARY
        planned = nrows * (1 + len(sh)) * len(seeds)
        scored = sum(1 for k in calls if k[0] == name)
        fully = sum(1 for k, v in calls.items() if k[0] == name and "func" in v and "judge" in v)
        kp = {int(k): v for k, v in sb[name]["kept_partners"].items()}
        excluded_pairs = sum(len(sh) - len(kp[i]) for i in range(nrows))
        recon[name] = {"planned_pair_seed_records": planned, "scored_records": scored, "scored_with_both_calls": fully,
                       "excluded_near_topic_pair_seed_records": excluded_pairs * len(seeds),
                       "analysed_pair_seed_records": scored - excluded_pairs * len(seeds),
                       "exclusion_timing": "scored first; dropped at analysis by the sealed near-topic rule (partner lists fixed in sbert.json before any LLM call)"}
    res["count_reconciliation"] = recon
    res["count_totals"] = {k: sum(v[k] for v in recon.values()) for k in
                           ("planned_pair_seed_records", "scored_records", "excluded_near_topic_pair_seed_records", "analysed_pair_seed_records")}
    res["progress_lines"] = lines
    res["call_errors"] = errors

    with integrity.open_new(os.path.join(PKG, a.out)) as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("per_shift", "dyadic_jackknife", "exact_sign_test", "exact_sign_flip", "count_totals")}, indent=1))


if __name__ == "__main__":
    main()
