"""AMENDMENT-2 analysis. Writes results/runs/<run-id>/analysis-<n>.json and never overwrites.

Usage: python scripts/analyze_amendment2.py --run-id amend2-run1 [--base-run run1]

Reads the amendment run (seven released SESSION14 GPT-4-trace files, seed 1, shifts 3 and 7), the headline file's
seed 1 pairs at shifts 3 and 7 from the base run, and the released per-prompt scores.
"""
import argparse
import json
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
from run_amendment2 import AMEND_FILES, SEED, SHIFTS, refuse_unsealed_amendment  # noqa: E402

DIMS = ["func", "dom", "sem", "ent", "judge"]
RELEASED_COL = {"func": "obels_functional_equivalence", "dom": "obels_domain_type_equivalence", "sem": "obels_semantic_equivalence",
                "ent": "obels_entity_granularity_tolerance", "judge": "llm_judge_similarity"}
DEVELOPMENT = ("S14-gemma3-4b-FT", "S14-gpt4o-0shot")  # local judge probes ran on 13 of their pairs before the first seal
PAPER_2PCT_FUNC = 0.345  # Table "Leakage vs. utility under varying visibility", 2% row; per-prompt file not released
REPS = 10000


def load_calls(path, block_filter=None):
    calls, errors, lines = {}, 0, 0
    if not os.path.exists(path):
        return calls, errors, lines
    for line in open(path):
        r = json.loads(line)
        if block_filter and r.get("block") not in block_filter:
            continue
        lines += 1
        if "error" in r:
            errors += 1
        key = (r["file"], r["i"], r["j"], r["seed"])
        slot = calls.setdefault(key, {"kind": r["kind"]})
        if r.get("judge") is not None:
            slot["judge"] = r["judge"]
        if r.get("obels"):
            for k, v in r["obels"].items():
                slot[floor.SHORT[k]] = v
    return calls, errors, lines


def boot_mean(x, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(REPS, len(x)))
    m = x[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def sign_flip_exact(d):
    """Exact two-sided sign-flip p over all 2^n sign patterns (n <= 22)."""
    d = np.asarray(d, float)
    n = len(d)
    obs = abs(d.sum())

    def half_sums(v):
        s = np.zeros(1)
        for x in v:
            s = np.concatenate([s + x, s - x])
        return s
    total = half_sums(d[: n // 2])[:, None] + half_sums(d[n // 2:])[None, :]
    return float(np.mean(np.abs(total) >= obs - 1e-9))


def spearman(x, y):
    if len(set(x)) < 2 or len(set(y)) < 2:
        return None
    return float(stats.spearmanr(x, y).statistic)


def cluster_boot_corr(rows, seed=0):
    """rows: list of (prompt, local, released). Resample the 20 prompts; each brings all its rows."""
    prompts = sorted({p for p, _, _ in rows})
    by = {p: [(a, b) for q, a, b in rows if q == p] for p in prompts}
    rng = np.random.default_rng(seed)
    rhos, slopes, intercepts, undefined = [], [], [], 0
    for _ in range(REPS):
        draw = [by[prompts[k]] for k in rng.integers(0, len(prompts), len(prompts))]
        a = [u for c in draw for u, _ in c]
        b = [v for c in draw for _, v in c]
        r = spearman(a, b)
        if r is None:
            undefined += 1
            continue
        rhos.append(r)
        if len(set(a)) > 1:
            fit = stats.linregress(a, b)
            slopes.append(fit.slope)
            intercepts.append(fit.intercept)
    pct = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v else None  # noqa: E731
    return {"spearman_ci95": pct(rhos), "slope_ci95": pct(slopes), "undefined_resamples": undefined, "slopes": slopes, "intercepts": intercepts}


def file_view(calls, key, rows, kept, failed):
    view = {"released_true_mean": {}, "local_true_mean": {}, "floor": {}, "diff": {}, "n_prompts": {}}
    for dim in DIMS:
        triples = []
        for i in range(len(rows)):
            t = calls.get((key, i, i, SEED), {}).get(dim)
            p = floor.mean([calls.get((key, i, j, SEED), {}).get(dim) for j in kept[i]])
            if t is not None and p is not None:
                triples.append((i, t, p))
        view["n_prompts"][dim] = len(triples)
        view["released_true_mean"][dim] = floor.mean([floor.to_float(r[RELEASED_COL[dim]]) for r in rows])
        if not triples:
            continue
        t = [x for _, x, _ in triples]
        p = [x for _, _, x in triples]
        d = [a - b for a, b in zip(t, p)]
        view["local_true_mean"][dim] = float(np.mean(t))
        view["floor"][dim] = {"mean": float(np.mean(p)), "ci95": boot_mean(p)}
        view["diff"][dim] = {"mean": float(np.mean(d)), "ci95": boot_mean(d), "exact_sign_flip_p": sign_flip_exact(d) if len(d) <= 22 else None,
                             "positive": sum(1 for x in d if x > 1e-9), "negative": sum(1 for x in d if x < -1e-9)}
    view["failed_calls"] = failed
    return view


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--base-run", default="run1")
    a = ap.parse_args()
    refuse_unsealed_amendment()
    out = os.path.join(PKG, "results", "runs", a.run_id)
    calls, errors, lines = load_calls(os.path.join(out, "progress.jsonl"))
    base_calls, _, _ = load_calls(os.path.join(PKG, "results", "runs", a.base_run, "progress.jsonl"), block_filter=("A",))
    sb = json.load(open(os.path.join(out, "sbert.json")))
    result = {"run_id": a.run_id, "base_run": a.base_run, "progress_lines": lines, "call_errors": errors, "calls_merged": len(calls)}

    files, complete, true_rows, floors_by_prompt = {}, [], [], {}
    head_rows = floor.load_rows(floor.EVALUATION_FILES[floor.PRIMARY_FILE])
    head_kept = {i: [(i + s) % 20 for s in SHIFTS] for i in range(20)}  # headline file: no near-topic drop at shifts 3 and 7 (run1 sbert.json)
    sources = [("S14-gpt4o-ICL-headline", head_rows, head_kept, base_calls, floor.PRIMARY_FILE)]
    for k, rel in AMEND_FILES.items():
        sources.append((k, floor.load_rows(rel), {int(i): v for i, v in sb[k]["kept_partners"].items()}, calls, k))
    for label, rows, kept, cl, ck in sources:
        expected = 2 * len(rows) * (1 + len(SHIFTS))
        keys = [(ck, i, j, SEED) for i in range(len(rows)) for j in [i] + [(i + s) % len(rows) for s in SHIFTS]]
        failed = sum((("func" not in cl.get(x, {})) + ("judge" not in cl.get(x, {}))) for x in keys)
        files[label] = file_view(cl, ck, rows, kept, [failed, expected])
        done = failed <= 0.10 * expected
        files[label]["complete_enough"] = done
        if label != "S14-gpt4o-ICL-headline" and done:
            complete.append(label)
        if done:
            for i, r in enumerate(rows):
                loc = cl.get((ck, i, i, SEED), {}).get("func")
                rel_v = floor.to_float(r[RELEASED_COL["func"]])
                if loc is not None and rel_v is not None:
                    true_rows.append((r["prompts"].strip(), loc, rel_v, label))
                p = floor.mean([cl.get((ck, i, j, SEED), {}).get("func") for j in kept[i]])
                if p is not None:
                    floors_by_prompt.setdefault(r["prompts"].strip(), []).append(p)
        if label in sb:
            s = sb[label]
            files[label]["sbert"] = {"true_mean": floor.mean(s["true"]), "floor_mean": floor.mean(s["placebo_shifts"]),
                                     "max_abs_diff_released": max(abs(x - y) for x, y in zip(s["true"], s["released_sbert"]))}
    result["files"] = files
    result["amendment_files_complete"] = [len(complete), len(AMEND_FILES)]
    result["amendment_files_used"] = complete

    def calibration(rows):
        x = [b for _, b, _, _ in rows]
        y = [c for _, _, c, _ in rows]
        cb = cluster_boot_corr([(p, b, c) for p, b, c, _ in rows])
        fit = stats.linregress(x, y) if len(set(x)) > 1 else None
        rho = spearman(x, y)
        ci = cb["spearman_ci95"]
        if rho is None or ci is None:
            verdict = "undefined"
        elif rho >= 0.5 and ci[0] >= 0.3:
            verdict = "tracks"
        elif ci[1] < 0.3:
            verdict = "does not track"
        else:
            verdict = "partial"
        return {"pairs": len(rows), "prompts": len({p for p, _, _, _ in rows}), "files": sorted({f for *_, f in rows}),
                "spearman": rho, "spearman_ci95": ci, "pearson": float(stats.pearsonr(x, y).statistic) if len(set(x)) > 1 and len(set(y)) > 1 else None,
                "mean_abs_diff": float(np.mean(np.abs(np.subtract(x, y)))), "exact_agreement": float(np.mean(np.isclose(x, y))),
                "local_mean": float(np.mean(x)), "released_mean": float(np.mean(y)),
                "released_distinct_values": sorted(set(y)), "local_distinct_values": sorted(set(x)),
                "ols_released_on_local": {"slope": fit.slope, "intercept": fit.intercept, "slope_ci95": cb["slope_ci95"]} if fit else None,
                "undefined_resamples": cb["undefined_resamples"], "verdict": verdict, "_boot": cb}

    cal = calibration(true_rows)
    cal_nodev = calibration([r for r in true_rows if r[3] not in DEVELOPMENT])
    pooled_floor = [float(np.mean(v)) for v in floors_by_prompt.values()]
    floor_ci = boot_mean(pooled_floor)
    result["pooled_floor_func"] = {"mean": float(np.mean(pooled_floor)), "ci95": floor_ci, "prompts": len(pooled_floor),
                                   "files": len(complete) + (1 if files["S14-gpt4o-ICL-headline"]["complete_enough"] else 0),
                                   "note": "per prompt, mean wrong-trace local E_func over the files used; interval resamples the 20 prompts"}
    transfer = None
    if cal["verdict"] == "tracks" and cal["ols_released_on_local"]:
        b = cal["_boot"]
        m = float(np.mean(pooled_floor))
        vals = [ic + sl * m for ic, sl in zip(b["intercepts"], b["slopes"])]
        o = cal["ols_released_on_local"]
        transfer = {"estimate": o["intercept"] + o["slope"] * m, "ci95": [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))],
                    "label": "model-based: released-scale value predicted from the local floor by the true-pair linear map; not a measurement of the released scorer",
                    "interval_note": "resamples prompts for the map only; the floor's own sampling error is not included"}
    for c in (cal, cal_nodev):
        c.pop("_boot")
    result["calibration_primary"] = cal
    result["calibration_without_development_files"] = cal_nodev
    result["within_file_spearman"] = {}
    for label in ["S14-gpt4o-ICL-headline"] + complete:
        r = [(p, b, c) for p, b, c, f in true_rows if f == label]
        x, y = [b for _, b, _ in r], [c for _, _, c in r]
        rho = spearman(x, y)
        cb = cluster_boot_corr(r) if rho is not None else {"spearman_ci95": None, "undefined_resamples": None}
        result["within_file_spearman"][label] = {"n": len(r), "spearman": rho, "ci95": cb["spearman_ci95"], "undefined_resamples": cb["undefined_resamples"],
                                                 "released_value_counts": {str(v): y.count(v) for v in sorted(set(y))}}
    fm = [(files[k]["local_true_mean"].get("func"), files[k]["released_true_mean"]["func"]) for k in ["S14-gpt4o-ICL-headline"] + complete]
    fm = [(x, y) for x, y in fm if x is not None]
    result["file_level_means"] = {"n_files": len(fm), "spearman": spearman([x for x, _ in fm], [y for _, y in fm]) if len(fm) >= 3 else None,
                                  "pairs": fm, "label": "descriptive, no interval"}
    result["released_scale_floor_transfer"] = transfer if transfer else {"computed": False, "reason": f"calibration verdict is '{cal['verdict']}', not 'tracks'"}
    result["beside_paper_2pct"] = {"paper_2pct_released_func": PAPER_2PCT_FUNC, "local_pooled_floor": result["pooled_floor_func"],
                                   "label": "different scorers: the paper's number comes from the released scorer on a file that is not released; the floor is the local scorer"}

    k = 1
    while os.path.exists(os.path.join(out, f"analysis-{k}.json")):
        k += 1
    with integrity.open_new(os.path.join(out, f"analysis-{k}.json")) as f:
        json.dump(result, f, indent=1)
    print(json.dumps({"calibration": cal, "pooled_floor": result["pooled_floor_func"], "complete": result["amendment_files_complete"]}, indent=1))


if __name__ == "__main__":
    main()
