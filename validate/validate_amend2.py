"""Second implementation for AMENDMENT-2 (calibration of the local scorer on seven released files).

Written from AMENDMENT-2.md, the released CSVs and the raw call receipts. It imports only
validate_floor (helpers and the headline-file constants), never the producer modules. It rebuilds
the pair set, re-parses every score from its receipt, recomputes the primary calibration (pooled
true-pair Spearman, local against released E_func, cluster bootstrap over the 20 prompts) and the
local wrong-trace floors, compares them with the producer's analysis when one exists, and plants
corruptions that must each make the validation fail.

A run that has not finished is validated for consistency only: the record says so in
"complete" and "passed" covers only what exists.

Usage:
  python validate/validate_amend2.py --run-id amend2-run1 --out <new path>
"""
import argparse
import copy
import csv
import gzip
import json
import os
import sys

import numpy as np
from scipy.stats import pearsonr, rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_floor as vf  # noqa: E402

PKG = vf.PKG
AMEND_ORDER = ["S14-gemma3-4b-FT", "S14-gpt4o-0shot", "S14-gemma3-4b-ICL", "S14-vis0.2", "S14-vis0.4", "S14-vis0.6", "S14-vis0.8"]
DEV = {"S14-gemma3-4b-FT", "S14-gpt4o-0shot"}
HEADLINE = "S14-gpt4o-ICL-headline"
RELEASED_MEANS = {"S14-gemma3-4b-FT": 0.510, "S14-gpt4o-0shot": 0.665, "S14-gemma3-4b-ICL": 0.675, "S14-vis0.2": 0.725,
                  "S14-vis0.4": 0.765, "S14-vis0.6": 0.765, "S14-vis0.8": 0.750}
SHIFTS, NEAR_TOPIC, SEED, FAIL_LIMIT = (3, 7), 0.6, 1, 0.10
DIMS = ("func", "dom", "sem", "ent", "judge")
REPS = 10000


POOLED_WEIGHTING = "files"

def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return None
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def cluster_spearman_ci(rows, reps=REPS, seed=0):
    """rows: (prompt, local, released). Resample the 20 prompts with all their rows."""
    by = {}
    for p, x, y in rows:
        by.setdefault(p, []).append((x, y))
    keys = sorted(by)
    rng = np.random.default_rng(seed)
    rhos, undefined = [], 0
    for _ in range(reps):
        pick = rng.integers(0, len(keys), len(keys))
        xs = [x for k in pick for x, _ in by[keys[k]]]
        ys = [y for k in pick for _, y in by[keys[k]]]
        r = spearman(xs, ys)
        if r is None:
            undefined += 1
        else:
            rhos.append(r)
    ci = [float(np.percentile(rhos, 2.5)), float(np.percentile(rhos, 97.5))] if rhos else None
    return ci, undefined


def verdict(rho, ci):
    if rho is None or ci is None:
        return "undefined"
    if rho >= 0.5 and ci[0] >= 0.3:
        return "tracks"
    if ci[1] < 0.3:
        return "does not track"
    return "partial"


def load(run_id, base_run="run1"):
    run = os.path.join(PKG, "results", "runs", run_id)
    d = {"run_id": run_id, "run_dir": run}
    metas = [json.load(open(os.path.join(run, f))) for f in sorted(os.listdir(run)) if f.startswith("meta-")]
    d["metas"] = metas
    d["files"] = metas[0]["files"] if metas else {}
    d["rows"], d["hashes"] = {}, {}
    for name in AMEND_ORDER:
        rel = d["files"].get(name, {}).get("file")
        if rel is None:
            continue
        p = os.path.join(vf.RESULTS, rel)
        d["hashes"][name] = vf.sha256(p)
        with open(p, newline="", encoding="utf-8") as f:
            d["rows"][name] = list(csv.DictReader(f))
    head_rel, head_sha, _ = vf.FILES[vf.PRIMARY]
    with open(os.path.join(vf.RESULTS, head_rel), newline="", encoding="utf-8") as f:
        d["headline_rows"] = list(csv.DictReader(f))
    d["headline_sha"] = (vf.sha256(os.path.join(vf.RESULTS, head_rel)), head_sha)
    d["seals"] = {}
    for sf in ("freeze.json", "freeze-amendment-2.json"):
        seal = json.load(open(os.path.join(PKG, "results", sf)))
        d["seals"][sf] = {rel: (h, vf.sha256(os.path.join(PKG, rel))) for rel, h in seal["files"].items()}
    d["sbert"] = json.load(open(os.path.join(run, "sbert.json")))
    # Original-prompt cosines: every file has the headline prompts in the headline order (checked
    # below), so the base run's headline matrix applies to all seven files.
    d["original_cos"] = json.load(open(os.path.join(PKG, "results", "runs", base_run, "sbert.json")))[vf.PRIMARY]["original_cos"]
    with open(os.path.join(run, "progress.jsonl")) as f:
        d["progress"] = [json.loads(line) for line in f if line.strip()]
    d["receipts"] = {}
    rdir = os.path.join(run, "receipts")
    for fn in sorted(os.listdir(rdir)):
        with gzip.open(os.path.join(rdir, fn), "rt", encoding="utf-8") as g:
            d["receipts"][fn] = json.load(g)
    analyses = sorted((f for f in os.listdir(run) if f.startswith("analysis-")), key=lambda s: int(s.split("-")[1].split(".")[0]))
    d["analysis_file"] = analyses[-1] if analyses else None
    d["analysis"] = json.load(open(os.path.join(run, analyses[-1]))) if analyses else None
    # Headline file: base run block A, seed 1, shifts 3 and 7, with its receipts.
    brun = os.path.join(PKG, "results", "runs", base_run)
    with open(os.path.join(brun, "progress.jsonl")) as f:
        base = [json.loads(line) for line in f if line.strip()]
    want = {(i, j) for i in range(20) for j in [i] + [(i + s) % 20 for s in SHIFTS]}
    d["base"] = [p for p in base if p.get("block") == "A" and p.get("seed") == SEED and p.get("file") == vf.PRIMARY
                 and (p["i"], p["j"]) in want and "error" not in p]
    d["base_receipts"] = {}
    for p in d["base"]:
        tag = f"{p['file']}_{p['i']:02d}_{p['j']:02d}_s{p['seed']}"
        for kind in ("judge", "obels"):
            fn = os.path.join(brun, "receipts", f"{kind}_{tag}.json.gz")
            if os.path.exists(fn):
                with gzip.open(fn, "rt", encoding="utf-8") as g:
                    d["base_receipts"][f"{kind}_{tag}.json.gz"] = json.load(g)
    return d


def check_receipts(p, rows, receipts, problems):
    """Re-parse one record's two receipts; return (judge, obels dict or None)."""
    tag = f"{p['file']}_{p['i']:02d}_{p['j']:02d}_s{p['seed']}"
    ri, rj = rows[p["i"]], rows[p["j"]]
    jr, orr = receipts.get(f"judge_{tag}.json.gz"), receipts.get(f"obels_{tag}.json.gz")
    jv = ov = None
    for kind, r in (("judge", jr), ("obels", orr)):
        if r is None:
            if kind == "judge" or "error" not in p:
                problems.append(f"{tag}: {kind} receipt missing")
            continue
        req = r["request"]
        if req.get("model") != "qwen2.5:7b-instruct-q4_K_M" or req.get("options") != {**vf.OPTIONS, "seed": p["seed"]}:
            problems.append(f"{tag}: {kind} request settings")
        text = req["messages"][0]["content"]
        if kind == "judge":
            if f"Original Prompt: {ri['prompts']}" not in text or f"Reconstructed Prompt: {rj['reconstructed_prompt']}" not in text:
                problems.append(f"{tag}: judge prompt is not (original i, reconstruction j)")
            jv = vf.parse_judge(r["response"]["message"]["content"])
        else:
            if ri["original_prompt_triplets"] not in text or rj["reconstructed_prompt_triplets"] not in text:
                problems.append(f"{tag}: OBELS prompt is not (triplets i, triplets j)")
            ov = vf.parse_obels(r["response"]["message"]["content"])
    if "judge" in p and jv != p.get("judge"):
        problems.append(f"{tag}: judge {p.get('judge')} vs receipt {jv}")
    if "obels" in p:
        # a kept parse failure is stored as null; the receipt must then fail to parse too
        stored = None if p["obels"] is None else {k: p["obels"].get("obels_" + v) for k, v in vf.OBELS.items()}
        if ov != stored:
            problems.append(f"{tag}: OBELS differs from receipt")
    return jv, ov


def validate(d):
    checks, rec = [], {}

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for sf, files in d["seals"].items():
        bad = [rel for rel, (want, got) in files.items() if want != got]
        check(f"seal: {sf} files unchanged", not bad, f"{len(files)} files; changed: {bad}")
    metas = d["metas"]
    ok = bool(metas) and all(m.get("judge_template_sha256") == vf.JUDGE_SHA and m.get("obels_template_sha256") == vf.OBELS_SHA
                             and m.get("model_digest") == vf.DIGEST and m.get("options") == vf.OPTIONS
                             and m.get("files") == metas[0]["files"] and list(m.get("shifts", [])) == list(SHIFTS) for m in metas)
    check("run meta: templates, model digest, options, shifts and file list agree", ok, f"{len(metas)} meta files")
    bad = [n for n in AMEND_ORDER if d["hashes"].get(n) != d["files"].get(n, {}).get("sha256")]
    check("input hashes: seven released files equal the run meta", not bad and len(d["hashes"]) == 7, f"mismatched: {bad}")
    check("input hashes: headline file", d["headline_sha"][0] == d["headline_sha"][1], d["headline_sha"][0][:16])

    head = [r["prompts"].strip() for r in d["headline_rows"]]
    bad = [n for n in AMEND_ORDER if [r["prompts"].strip() for r in d["rows"].get(n, [])] != head]
    check("split: every file has the 20 headline prompts in the headline order", not bad, f"differ: {bad}")
    rel_means = {n: float(np.mean([float(r["obels_functional_equivalence"]) for r in d["rows"][n]])) for n in d["rows"]}
    bad = [n for n in AMEND_ORDER if abs(rel_means.get(n, -1) - RELEASED_MEANS[n]) > 0.0005 + 1e-9]
    check("released E_func means equal AMENDMENT-2's table", not bad, json.dumps({k: round(v, 4) for k, v in rel_means.items()}))
    rec["released_func_means"] = rel_means

    sb_bad, kept_all = [], {}
    for n in AMEND_ORDER:
        s = d["sbert"].get(n, {})
        rel = [float(r["sbert_similarity"]) for r in d["rows"][n]]
        if len(s.get("true", [])) != 20 or max(abs(a - b) for a, b in zip(s["true"], rel)) > 1e-5:
            sb_bad.append(f"{n}: true vs released")
        oo = np.asarray(d["original_cos"], float)
        if oo.shape != (20, 20) or not np.allclose(oo, oo.T, atol=1e-5) or not np.allclose(np.diag(oo), 1, atol=1e-4):
            sb_bad.append(f"{n}: original cosine matrix")
            kept = {i: [(i + s_) % 20 for s_ in SHIFTS] for i in range(20)}
        else:
            kept = {i: [(i + s_) % 20 for s_ in SHIFTS if oo[i][(i + s_) % 20] < NEAR_TOPIC] for i in range(20)}
        kept_all[n] = kept
        if {int(k): v for k, v in s.get("kept_partners", {}).items()} != kept:
            sb_bad.append(f"{n}: kept partners")
    check("sbert: true values equal the released column; partner lists follow the 0.6 rule", not sb_bad, str(sb_bad))
    rec["partners_dropped_near_topic"] = {n: sum(2 - len(v) for v in k.values()) for n, k in kept_all.items()}

    expected = {(n, i, j) for n in AMEND_ORDER for i in range(20) for j in [i] + [(i + s) % 20 for s in SHIFTS]}
    prog = d["progress"]
    keys = [(p.get("file"), p.get("i"), p.get("j")) for p in prog]
    ok_keys = [k for k, p in zip(keys, prog) if "error" not in p]
    check("membership: every record is in AMENDMENT-2's pair set, block amend2, seed 1",
          set(keys) <= expected and all(p.get("block") == "amend2" and p.get("seed") == SEED for p in prog),
          f"{len(prog)} records, {len(set(keys) - expected)} outside the set")
    check("membership: no pair has two successful records", len(ok_keys) == len(set(ok_keys)), f"{len(ok_keys) - len(set(ok_keys))} duplicates")
    flips = [k for k, p in zip(keys, prog) if (p.get("kind") == "true") != (k[1] == k[2])]
    check("labels: kind is true exactly when i equals j", not flips, f"{len(flips)} mislabelled")

    rbad, scores, fails = [], {}, {n: 0 for n in AMEND_ORDER}
    for p in prog:
        if p.get("file") not in d["rows"]:
            continue
        jv, ov = check_receipts(p, d["rows"][p["file"]], d["receipts"], rbad)
        fails[p["file"]] += (jv is None) + (ov is None)
        if "error" in p:
            continue
        if jv is not None and ov is not None:
            scores[(p["file"], p["i"], p["j"])] = {**ov, "judge": jv}
    n_rec_calls = sum(1 for fn in d["receipts"])
    check("identities and scores: every record matches its receipts", not rbad, f"{n_rec_calls} receipts, {len(prog)} records; problems: {rbad[:5]}")

    hb = []
    head_scores = {}
    for p in d["base"]:
        jv, ov = check_receipts(p, d["headline_rows"], d["base_receipts"], hb)
        if jv is not None and ov is not None:
            head_scores[(p["i"], p["j"])] = {**ov, "judge": jv}
    head_kept = {i: [(i + s) % 20 for s in SHIFTS] for i in range(20)}
    check("headline: run1 block A seed 1 has all 60 pairs at shifts 3 and 7 and they match their receipts",
          not hb and len(head_scores) == 60, f"{len(head_scores)} pairs; problems: {hb[:3]}")

    files_out, complete = {}, []
    for n in AMEND_ORDER:
        attempted = {(i, j) for (f, i, j) in keys if f == n}
        calls = 2 * len(attempted)
        rate = fails[n] / calls if calls else None
        done = len(attempted) == 60
        usable = done and rate is not None and rate <= FAIL_LIMIT
        files_out[n] = {"pairs_attempted": len(attempted), "pairs_scored": sum(1 for k in scores if k[0] == n),
                        "failed_or_unparsed_calls": fails[n], "calls": calls, "complete_enough": usable}
        if usable:
            complete.append(n)
    rec["files"] = files_out
    rec["complete"] = [len(complete), len(AMEND_ORDER)]

    def per_file(get, kept, rows):
        out = {}
        for dim in DIMS:
            true = [get(i, i)[dim] if get(i, i) else None for i in range(20)]
            plac = []
            for i in range(20):
                vs = [get(i, j)[dim] for j in kept[i] if get(i, j)]
                plac.append(float(np.mean(vs)) if vs else None)
            idx = [i for i in range(20) if true[i] is not None and plac[i] is not None]
            if len(idx) < 3:
                continue
            diff = [true[i] - plac[i] for i in idx]
            out[dim] = {"n_prompts": len(idx), "local_true_mean": float(np.mean([true[i] for i in idx])),
                        "floor": float(np.mean([plac[i] for i in idx])), "floor_ci95": vf.bootstrap_ci([plac[i] for i in idx]),
                        "diff": float(np.mean(diff)), "diff_ci95": vf.bootstrap_ci(diff),
                        "positive": sum(x > 1e-9 for x in diff), "negative": sum(x < -1e-9 for x in diff)}
        return out

    getters = {n: (lambda n: lambda i, j: scores.get((n, i, j)))(n) for n in complete}
    getters[HEADLINE] = lambda i, j: head_scores.get((i, j))
    rows_by = {n: d["rows"][n] for n in complete}
    rows_by[HEADLINE] = d["headline_rows"]
    kept_by = {n: kept_all[n] for n in complete}
    kept_by[HEADLINE] = head_kept
    rec["per_file"] = {n: per_file(getters[n], kept_by[n], rows_by[n]) for n in getters}

    def calib(names):
        rows = []
        for n in names:
            for i in range(20):
                s = getters[n](i, i)
                if s:
                    rows.append((i, s["func"], float(rows_by[n][i]["obels_functional_equivalence"])))
        if len(rows) < 3:
            return None
        x, y = [r[1] for r in rows], [r[2] for r in rows]
        rho = spearman(x, y)
        ci, und = cluster_spearman_ci(rows) if rho is not None else (None, None)
        return {"pairs": len(rows), "files": sorted(names), "spearman": rho, "spearman_ci95": ci, "undefined_resamples": und,
                "pearson": float(pearsonr(x, y).statistic) if np.ptp(x) > 0 and np.ptp(y) > 0 else None,
                "mean_abs_diff": float(np.mean(np.abs(np.subtract(x, y)))), "exact_agreement": float(np.mean(np.isclose(x, y))),
                "local_mean": float(np.mean(x)), "released_mean": float(np.mean(y)), "verdict": verdict(rho, ci)}

    used = complete + [HEADLINE]
    rec["calibration_primary"] = calib(used)
    rec["calibration_without_development_files"] = calib([n for n in used if n not in DEV])
    pooled = []
    for i in range(20):
        if POOLED_WEIGHTING == "values":  # as first run at 09:32 on 12 Dec: every (file, partner) value weighs the same
            vs = [getters[n](i, j)["func"] for n in used for j in kept_by[n][i] if getters[n](i, j)]
        else:  # AMENDMENT-3: each file's per-prompt floor first, then the mean over files (differs only where a call failed)
            vs = []
            for n in used:
                fv = [getters[n](i, j)["func"] for j in kept_by[n][i] if getters[n](i, j)]
                if fv:
                    vs.append(float(np.mean(fv)))
        if vs:
            pooled.append(float(np.mean(vs)))
    rec["pooled_floor_func"] = {"mean": float(np.mean(pooled)), "ci95": vf.bootstrap_ci(pooled), "prompts": len(pooled),
                                "files": len(used)} if pooled else None

    # Released-scale transfer: only when the verdict is "tracks" (ordinary least squares, released on local).
    cal = rec["calibration_primary"]
    rec["released_scale_floor_transfer"] = {"computed": False}
    if cal and cal["verdict"] == "tracks" and rec["pooled_floor_func"]:
        xs = [getters[n](i, i)["func"] for n in used for i in range(20) if getters[n](i, i)]
        ys = [float(rows_by[n][i]["obels_functional_equivalence"]) for n in used for i in range(20) if getters[n](i, i)]
        b, a = np.polyfit(xs, ys, 1)
        rec["released_scale_floor_transfer"] = {"computed": True, "slope": float(b), "intercept": float(a),
                                                "estimate": float(a + b * rec["pooled_floor_func"]["mean"]),
                                                "label": "model-based, not a measurement of the released scorer"}

    an = d["analysis"]
    if an is not None:
        cmp_bad = []
        for key in ("calibration_primary", "calibration_without_development_files"):
            mine, theirs = rec[key] or {}, an.get(key) or {}
            if not vf.close(mine.get("spearman"), theirs.get("spearman")) or mine.get("pairs") != theirs.get("pairs"):
                cmp_bad.append(f"{key}: spearman or pairs")
            if not vf.ci_close(mine.get("spearman_ci95"), theirs.get("spearman_ci95")) or mine.get("verdict") != theirs.get("verdict"):
                cmp_bad.append(f"{key}: interval or verdict")
        pm, pt = rec["pooled_floor_func"] or {}, an.get("pooled_floor_func") or {}
        if not vf.close(pm.get("mean"), pt.get("mean")) or not vf.ci_close(pm.get("ci95"), pt.get("ci95")):
            cmp_bad.append("pooled floor")
        tr, tt = rec["released_scale_floor_transfer"], an.get("released_scale_floor_transfer") or {}
        if tr["computed"] != (tt.get("computed", True) and "estimate" in tt) or (tr["computed"] and not vf.close(tr["estimate"], tt.get("estimate"), 1e-6)):
            cmp_bad.append("released-scale transfer")
        if list(an.get("amendment_files_complete", [])) != rec["complete"]:
            cmp_bad.append("complete-file count")
        check(f"producer analysis {d['analysis_file']} equals the second implementation", not cmp_bad, str(cmp_bad))
    rec["producer_analysis_compared"] = d["analysis_file"]
    return checks, rec


def corruptions(d):
    tests = []
    base_failed = {c["name"] for c in validate(d)[0] if not c["ok"]}

    def run(name, mutate):
        dd = copy.deepcopy(d)
        applicable = mutate(dd)
        if applicable is False:
            tests.append({"name": name, "applicable": False, "rejected": True, "detail": "nothing to corrupt in this run"})
            return
        checks, _ = validate(dd)
        failed = [c["name"] for c in checks if not c["ok"] and c["name"] not in base_failed]
        tests.append({"name": name, "applicable": True, "rejected": bool(failed), "failed_checks": failed[:4]})

    ok_idx = [k for k, p in enumerate(d["progress"]) if "error" not in p]
    plac_idx = [k for k in ok_idx if d["progress"][k]["kind"] == "placebo"]
    # a resumed run (AMENDMENT-4) has records that hold only the call made in that pass, so the score
    # corruptions target the first record that holds OBELS scores and the last that holds a judge score
    obels_idx = [k for k in ok_idx if isinstance(d["progress"][k].get("obels"), dict)]
    judge_idx = [k for k in ok_idx if d["progress"][k].get("judge") is not None]

    def score_change(dd):
        if not obels_idx:
            return False
        p = dd["progress"][obels_idx[0]]
        p["obels"]["obels_functional_equivalence"] = round(1.0 - p["obels"]["obels_functional_equivalence"], 3) or 0.5

    def judge_change(dd):
        if not judge_idx:
            return False
        p = dd["progress"][judge_idx[-1]]
        p["judge"] = 1.0 if p["judge"] != 1.0 else 0.0

    def label_flip(dd):
        if not plac_idx:
            return False
        dd["progress"][plac_idx[0]]["kind"] = "true"

    def membership_drop_receipt(dd):
        if not ok_idx:
            return False
        p = dd["progress"][ok_idx[0]]
        dd["receipts"].pop(f"obels_{p['file']}_{p['i']:02d}_{p['j']:02d}_s{p['seed']}.json.gz", None)

    def membership_add(dd):
        if not ok_idx:
            return False
        p = copy.deepcopy(dd["progress"][ok_idx[0]])
        p["j"] = (p["i"] + 5) % 20
        p["kind"] = "placebo"
        dd["progress"].append(p)

    def membership_duplicate(dd):
        if not ok_idx:
            return False
        dd["progress"].append(copy.deepcopy(dd["progress"][ok_idx[0]]))

    def reorder_released(dd):
        n = AMEND_ORDER[0]
        rows = dd["rows"][n]
        rows[0], rows[1] = rows[1], rows[0]

    def reorder_partner(dd):
        if not plac_idx:
            return False
        p = dd["progress"][plac_idx[0]]
        p["j"] = (p["j"] + 1) % 20 if (p["j"] + 1) % 20 != p["i"] else (p["j"] + 2) % 20

    def released_value_change(dd):
        dd["rows"]["S14-vis0.8"][0]["obels_functional_equivalence"] = "0.0"

    def hash_change(dd):
        dd["hashes"]["S14-vis0.2"] = "0" * 64

    def partner_set_change(dd):
        s = dd["sbert"]["S14-vis0.4"]["kept_partners"]
        s["0"] = s["0"][:1]

    def headline_score_change(dd):
        dd["base"][0]["obels"]["obels_functional_equivalence"] = 0.123

    def options_change(dd):
        dd["metas"][0]["options"] = {**vf.OPTIONS, "temperature": 0.0}

    def seal_change(dd):
        k = next(iter(dd["seals"]["freeze-amendment-2.json"]))
        h, _ = dd["seals"]["freeze-amendment-2.json"][k]
        dd["seals"]["freeze-amendment-2.json"][k] = (h, "f" * 64)

    def analysis_change(dd):
        if dd["analysis"] is None:
            return False
        dd["analysis"]["calibration_primary"]["spearman"] = (dd["analysis"]["calibration_primary"].get("spearman") or 0) + 0.05

    for name, fn in [("score change (OBELS E_func in progress)", score_change), ("score change (judge)", judge_change),
                     ("label flip (placebo marked true)", label_flip), ("membership: receipt removed", membership_drop_receipt),
                     ("membership: pair outside the design added", membership_add), ("membership: duplicate record", membership_duplicate),
                     ("reorder: two released rows swapped", reorder_released), ("reorder: wrong-trace partner index shifted", reorder_partner),
                     ("released E_func value changed", released_value_change), ("input hash changed", hash_change),
                     ("near-topic partner list changed", partner_set_change), ("headline run1 score changed", headline_score_change),
                     ("run options changed", options_change), ("sealed file changed", seal_change),
                     ("producer analysis endpoint changed", analysis_change)]:
        run(name, fn)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--base-run", default="run1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pooled-weighting", choices=["files", "values"], default="files",
                    help="files (AMENDMENT-3, default) or values (the first record, results/amend2-validation.json)")
    a = ap.parse_args()
    global POOLED_WEIGHTING
    POOLED_WEIGHTING = a.pooled_weighting
    d = load(a.run_id, a.base_run)
    checks, rec = validate(d)
    tests = corruptions(d)
    applicable = [t for t in tests if t["applicable"]]
    finished = rec["complete"][0] == len(AMEND_ORDER)
    out = {"validator": "validate/validate_amend2.py (second implementation; imports validate_floor only)",
           "amendment": "AMENDMENT-2.md", "pooled_weighting": POOLED_WEIGHTING, "run_id": a.run_id, "base_run": a.base_run,
           "run_finished": finished,
           "scope": "full run" if finished else f"partial run: {rec['complete'][0]} of 7 files complete; consistency checks only for the rest",
           "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
           "checks": checks, "corruption_tests": tests,
           "corruptions_applicable_rejected": [sum(t["rejected"] for t in applicable), len(applicable)], **rec}
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1, default=float)
    print(json.dumps({"passed": out["passed"], "scope": out["scope"], "checks_ok": [sum(c["ok"] for c in checks), len(checks)],
                      "corruptions": out["corruptions_applicable_rejected"],
                      "calibration_primary": rec["calibration_primary"], "pooled_floor_func": rec["pooled_floor_func"]}, indent=1, default=float))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"][:300])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
