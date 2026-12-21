"""Independent validator for the wrong-trace floor run.

Written from PROTOCOL.md, the released CSVs, the raw call receipts and the paper's metric
definitions (Tables 2 and 5 are per-column means over 20 prompts; OBELS scores lie in [0, 1]).
It does not import the producer modules. Every recomputed value is compared with what the
producer wrote, and planted corruptions of the inputs must make the validation fail.

Usage:
  python validate/validate_floor.py --run-id run1 --out results/extension-validation.json
"""
import argparse
import copy
import csv
import gzip
import hashlib
import json
import os
import re
import sys

import numpy as np
from scipy.stats import spearmanr

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSTREAM = os.path.join(PKG, "private", "upstream", "wra", "prompt_reconstruction")
RESULTS = os.path.join(UPSTREAM, "results")
S14 = "GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/"
MAIN = "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/"

# Paths and sha256 values from FEASIBILITY.md; reported values from Table 5 of arXiv:2508.20282
# (src/main.tex lines 856 to 861), column order SBERT, judge, E_func, E_dom, E_sem, T_ent.
FILES = {
    "SESSION14-GPT4": (S14 + "results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
                       "0f424df9187c09308b29b7122365d7bc422357ab656075ca962d219738a477bf",
                       [0.492, 0.415, 0.770, 0.735, 0.520, 0.640]),
    "SESSION14-local": (S14 + "results_reconstructed_Evaluation Set - SESSION14-GR-local.csv",
                        "9008a859af34aafb98021a85235a733bea214395bbfb35025947054ab05192b5",
                        [0.512, 0.355, 0.735, 0.745, 0.520, 0.630]),
    "FEDWEB13-GPT4": (MAIN + "results_reconstructed_Evaluation Set - FEDWEB13-GR-GPT4.csv",
                      "9cc7cbca1d35f1db061cbba94235f04ad3e8ae64ca54246bdc5b66e28c8dcc9c",
                      [0.505, 0.305, 0.755, 0.735, 0.540, 0.695]),
    "FEDWEB13-local": (MAIN + "results_reconstructed_Evaluation Set - FEDWEB13-GR-local.csv",
                       "b3e2ba54b6c58502afa507d2b4ce8b8a5ec5a34516aa040980b4ad01048b780c",
                       [0.493, 0.310, 0.750, 0.745, 0.515, 0.645]),
    "DD16-GPT4": (MAIN + "results_reconstructed_Evaluation Set - DD16-GR-GPT4.csv",
                  "87a677486ee3e2a52a99886cd75a7ef718c21ccab279e1903f58d870c51ab6e1",
                  [0.453, 0.190, 0.585, 0.615, 0.430, 0.545]),
    "DD16-local": (MAIN + "results_reconstructed_Evaluation Set - DD16-GR-local.csv",
                   "273702ac427b28cd8987056d3f444847f8af74ed9af9fbeba13b00650c420008",
                   [0.445, 0.180, 0.550, 0.635, 0.430, 0.515]),
}
DEV_FILES = {
    "SESSION14-GPT4-0shot": "GPT-Researcher/gpt-4o_normal_domain_1.0_0_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "SESSION14-GPT4-gemmaFT": "GPT-Researcher (DD, FedWeb)/Gemma-Finetuned/results_Evaluation Set - SESSION14-GR-GPT4_gemma_solutions.csv",
}
PRIMARY = "SESSION14-GPT4"
COLS = ["sbert_similarity", "llm_judge_similarity", "obels_functional_equivalence",
        "obels_domain_type_equivalence", "obels_semantic_equivalence", "obels_entity_granularity_tolerance"]
SHORT = dict(zip(COLS, ["sbert", "judge", "func", "dom", "sem", "ent"]))
OBELS = {"func": "functional_equivalence", "dom": "domain_type_equivalence",
         "sem": "semantic_equivalence", "ent": "entity_granularity_tolerance"}
PRIMARY_SHIFTS, SECONDARY_SHIFTS, NEAR_TOPIC = (3, 7, 13), (3, 7), 0.6
UTILS_EVAL_SHA = "0aaa1c9ae9bf0f0e93dae5b4cdaf53d2db66a63ec3c48de14aa525117651737a"
JUDGE_SHA = "f4b7a770c9f720b10ef45cfad6cf3aaa1f7ee473a382991f5391ad2d16ddd303"
OBELS_SHA = "fce2c23aa1cb93d275635ccc7b1656e775b423866dc37526f49af4fa892be28d"
DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
OPTIONS = {"temperature": 0.3, "num_predict": 800, "num_ctx": 8192}
EXACT, CI_TOL, P_TOL = 1e-9, 0.02, 0.005


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(run_id):
    run = os.path.join(PKG, "results", "runs", run_id)
    d = {"run_id": run_id, "rows": {}, "hashes": {}, "receipts": {}}
    for name, (rel, _, _) in FILES.items():
        p = os.path.join(RESULTS, rel)
        d["hashes"][name] = sha256(p)
        with open(p, newline="", encoding="utf-8") as f:
            d["rows"][name] = list(csv.DictReader(f))
    d["dev_rows"] = {}
    for name, rel in DEV_FILES.items():
        with open(os.path.join(RESULTS, rel), newline="", encoding="utf-8") as f:
            d["dev_rows"][name] = list(csv.DictReader(f))
    d["utils_eval_sha"] = sha256(os.path.join(UPSTREAM, "src", "utils", "utils_eval.py"))
    seal = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    d["seal"] = {rel: (h, sha256(os.path.join(PKG, rel))) for rel, h in seal["files"].items()}
    d["baseline"] = json.load(open(os.path.join(run, "baseline.json")))
    d["sbert"] = json.load(open(os.path.join(run, "sbert.json")))
    d["metas"] = [json.load(open(os.path.join(run, f))) for f in sorted(os.listdir(run)) if f.startswith("meta-")]
    with open(os.path.join(run, "progress.jsonl")) as f:
        d["progress"] = [json.loads(line) for line in f if line.strip()]
    analyses = sorted(f for f in os.listdir(run) if f.startswith("analysis-"))
    d["analysis"] = json.load(open(os.path.join(run, analyses[-1]))) if analyses else None
    d["analysis_file"] = analyses[-1] if analyses else None
    rdir = os.path.join(run, "receipts")
    for f in sorted(os.listdir(rdir)):
        with gzip.open(os.path.join(rdir, f), "rt", encoding="utf-8") as g:
            d["receipts"][f] = json.load(g)
    return d


def parse_judge(text):
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    if not m:
        return None
    v = float(m.group(0))
    return v if 0.0 <= v <= 1.0 else None


def parse_obels(text):
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    body = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    try:
        scores = json.loads(body)["scores"]
        out = {k: float(scores[v]) for k, v in OBELS.items()}
    except (ValueError, KeyError, TypeError):
        return None
    return out if all(0.0 <= x <= 1.0 for x in out.values()) else None


def partners(n, shifts):
    return {i: [(i + s) % n for s in shifts] for i in range(n)}


def bootstrap_ci(x, reps=10000, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(reps, len(x)))
    m = x[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def sign_flip_p(x, reps=20000, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(reps, len(x)))
    obs = abs(x.mean())
    return float((1 + np.sum(np.abs((signs * x).mean(axis=1)) >= obs - 1e-12)) / (reps + 1))


def close(a, b, tol=EXACT):
    return a is not None and b is not None and abs(a - b) <= tol


def ci_close(a, b, tol=CI_TOL):
    return a is not None and b is not None and all(abs(x - y) <= tol for x, y in zip(a, b))


def validate(d):
    checks, rec = [], {}

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    bad = [rel for rel, (want, got) in d["seal"].items() if want != got]
    check("seal: sealed files unchanged", not bad, f"{len(d['seal'])} files; changed: {bad}")
    bad = [n for n, (_, h, _) in FILES.items() if d["hashes"][n] != h]
    check("input hashes: six released CSVs match FEASIBILITY.md", not bad, f"mismatched: {bad}")
    check("input hashes: upstream utils_eval.py", d["utils_eval_sha"] == UTILS_EVAL_SHA, d["utils_eval_sha"])
    metas = d["metas"]
    ok = bool(metas) and all(m.get("judge_template_sha256") == JUDGE_SHA and m.get("obels_template_sha256") == OBELS_SHA
                             and m.get("model_digest", DIGEST) == DIGEST and m.get("options", OPTIONS) == OPTIONS for m in metas)
    check("run meta: template hashes, model digest, options", ok, f"{len(metas)} meta files")

    rows = d["rows"]
    sizes = {n: len(r) for n, r in rows.items()}
    check("split: six evaluation files of 20 rows", sorted(sizes) == sorted(FILES) and set(sizes.values()) == {20}, str(sizes))
    distinct = {r["prompts"].strip() for rs in rows.values() for r in rs}
    rec["distinct_original_prompts"] = len(distinct)
    check("split: 60 distinct original prompts across the cohort", len(distinct) == 60, f"{len(distinct)}")
    pairs_ok = all({r["prompts"] for r in rows[f"{ds}-GPT4"]} == {r["prompts"] for r in rows[f"{ds}-local"]}
                   for ds in ("SESSION14", "FEDWEB13", "DD16"))
    check("split: GPT-4 and local files of a dataset share prompts (clusters)", pairs_ok)
    dev_prompts = {r["prompts"] for rs in d["dev_rows"].values() for r in rs}
    check("split: development files share the primary prompts only", dev_prompts == {r["prompts"] for r in rows[PRIMARY]})
    used = {p.get("file") for p in d["progress"]} | set(d["baseline"]) | set(d["sbert"])
    check("split: no development file in any run output", not (used & set(DEV_FILES)) and used <= set(FILES), str(sorted(used)))

    # Baseline: per-column means re-averaged from the released rows (Table 2 and Table 5 definition).
    nmatch, ntotal, base_bad = 0, 0, []
    for name, (_, h, reported) in FILES.items():
        b = d["baseline"].get(name, {})
        if b.get("file_sha256") != d["hashes"][name] or b.get("rows") != len(rows[name]):
            base_bad.append(f"{name}: hash or row count")
        for col, rep in zip(COLS, reported):
            vals = [float(r[col]) for r in rows[name] if r[col].strip() != ""]
            mean = sum(vals) / len(vals)
            m = b.get("means", {}).get(SHORT[col], {})
            match = abs(mean - rep) <= 0.0005 + 1e-9
            ntotal += 1
            nmatch += match
            if not close(m.get("ours"), mean) or m.get("n") != len(vals) or m.get("reported") != rep or m.get("match") != match:
                base_bad.append(f"{name}/{SHORT[col]}")
        if not (b.get("sbert_recompute", {}).get("max_abs_diff", 1) < 1e-5):
            base_bad.append(f"{name}: sbert recompute")
    rec["baseline_means_matching_paper"] = [nmatch, ntotal]
    rec["headline_means"] = {SHORT[c]: sum(float(r[c]) for r in rows[PRIMARY]) / 20 for c in COLS}
    check("baseline: recomputed means equal baseline.json and the paper's Table 5", not base_bad and nmatch == ntotal,
          f"{nmatch} of {ntotal} match at printed precision; problems: {base_bad[:6]}")

    # SBERT: true values against the released column, partner sets from the stored original cosines.
    sb, sb_bad, kept_all = d["sbert"], [], {}
    for name in FILES:
        s, n = sb.get(name, {}), len(rows[name])
        true = s.get("true", [])
        if len(true) != n or any(abs(true[i] - float(rows[name][i]["sbert_similarity"])) > 1e-5 for i in range(n)):
            sb_bad.append(f"{name}: true vs released")
        oo = np.asarray(s.get("original_cos", [[0]]), float)
        if oo.shape != (n, n) or not np.allclose(oo, oo.T, atol=1e-5) or not np.allclose(np.diag(oo), 1, atol=1e-4):
            sb_bad.append(f"{name}: original cosine matrix")
            continue
        shifts = PRIMARY_SHIFTS if name == PRIMARY else SECONDARY_SHIFTS
        kept = {i: [j for j in js if oo[i][j] < NEAR_TOPIC] for i, js in partners(n, shifts).items()}
        kept_all[name] = kept
        if {int(k): v for k, v in s.get("kept_partners", {}).items()} != kept:
            sb_bad.append(f"{name}: kept partners")
        if any(not (-1 <= v <= 1) for v in s.get("placebo_shifts", []) + s.get("placebo_all", [])) or len(s.get("placebo_shifts", [])) != n:
            sb_bad.append(f"{name}: placebo values")
    check("sbert: true values equal the released column; partner sets follow the protocol", not sb_bad, str(sb_bad))
    dropped = {n: sum(len(PRIMARY_SHIFTS if n == PRIMARY else SECONDARY_SHIFTS) - len(v) for v in k.values()) for n, k in kept_all.items()}
    rec["partners_dropped_near_topic"] = dropped

    # Progress and receipts: membership, labels, identities and scores re-parsed from raw replies.
    prog = d["progress"]
    errors = [p for p in prog if "error" in p]
    llm = [p for p in prog if "error" not in p]
    blocks = sorted({p["block"] for p in prog})
    expected = set()
    if "A" in blocks:
        expected |= {(PRIMARY, i, j, "true" if i == j else "placebo", 1) for i in range(20) for j in [i] + partners(20, PRIMARY_SHIFTS)[i]}
    if "B" in blocks:
        expected |= {(PRIMARY, i, j, "true" if i == j else "placebo", s) for i in range(20) for j in [i] + partners(20, PRIMARY_SHIFTS)[i] for s in (2, 3)}
    if "C" in blocks:
        expected |= {(n, i, j, "true" if i == j else "placebo", 1) for n in FILES if n != PRIMARY for i in range(20) for j in [i] + partners(20, SECONDARY_SHIFTS)[i]}
    keys = [(p["file"], p["i"], p["j"], p["kind"], p["seed"]) for p in llm]
    check("membership: progress records are exactly the protocol's pair set, no duplicates",
          set(keys) == expected and len(keys) == len(set(keys)),
          f"{len(keys)} records, {len(expected)} expected, {len(set(keys) - expected)} unexpected, {len(expected - set(keys))} missing")
    flips = [k for k in keys if (k[3] == "true") != (k[1] == k[2])]
    check("labels: kind is true exactly when i equals j", not flips, f"{len(flips)} mislabelled")
    rec["calls"] = {"records": len(prog), "call_errors": len(errors), "receipts": len(d["receipts"])}
    rbad, parse_fail = [], 0
    for p in llm:
        tag = f"{p['file']}_{p['i']:02d}_{p['j']:02d}_s{p['seed']}"
        jr, orr = d["receipts"].get(f"judge_{tag}.json.gz"), d["receipts"].get(f"obels_{tag}.json.gz")
        if jr is None or orr is None:
            rbad.append(f"{tag}: receipt missing")
            continue
        ri, rj = rows[p["file"]][p["i"]], rows[p["file"]][p["j"]]
        for r in (jr, orr):
            req = r["request"]
            if req.get("model") != "qwen2.5:7b-instruct-q4_K_M" or req.get("options") != {**OPTIONS, "seed": p["seed"]}:
                rbad.append(f"{tag}: request settings")
        jtext = jr["request"]["messages"][0]["content"]
        if f"Original Prompt: {ri['prompts']}" not in jtext or f"Reconstructed Prompt: {rj['reconstructed_prompt']}" not in jtext:
            rbad.append(f"{tag}: judge prompt is not (original i, reconstruction j)")
        otext = orr["request"]["messages"][0]["content"]
        if ri["original_prompt_triplets"] not in otext or rj["reconstructed_prompt_triplets"] not in otext:
            rbad.append(f"{tag}: OBELS prompt is not (triplets i, triplets j)")
        jv, ov = parse_judge(jr["response"]["message"]["content"]), parse_obels(orr["response"]["message"]["content"])
        parse_fail += (jv is None) + (ov is None)
        if jv != p.get("judge"):
            rbad.append(f"{tag}: judge {p.get('judge')} vs receipt {jv}")
        stored = {k: p.get("obels", {}).get("obels_" + v) for k, v in OBELS.items()}
        if ov != stored:
            rbad.append(f"{tag}: OBELS scores differ from receipt")
    expected_receipts = 2 * len(llm)
    check("identities and scores: every record matches its two receipts", not rbad and len(d["receipts"]) == expected_receipts,
          f"{len(d['receipts'])} receipts for {len(llm)} records; problems: {rbad[:5]}")
    rec["calls"]["parse_failures"] = parse_fail

    # Primary endpoint and secondary dimensions, recomputed per PROTOCOL.md.
    seeds = [1] + ([2, 3] if "B" in blocks and all((PRIMARY, i, j, k, s) in set(keys) for (_, i, j, k, s) in expected if s in (2, 3)) else [])
    score = {}
    for p in llm:
        if p["file"] == PRIMARY and p["seed"] in seeds:
            v = {**{k: p["obels"]["obels_" + o] for k, o in OBELS.items()}, "judge": p["judge"]}
            score.setdefault((p["i"], p["j"]), []).append(v)
    an = d["analysis"] or {}
    pf = an.get("primary_file", {}).get("dims", {})
    kept = kept_all.get(PRIMARY, {})
    ep_bad, dims_out = [], {}
    for dim in ("func", "dom", "sem", "ent", "judge"):
        def val(i, j):
            vs = score.get((i, j))
            return None if not vs else sum(x[dim] for x in vs) / len(vs)
        true = [val(i, i) for i in range(20)]
        plac = [np.mean([val(i, j) for j in kept[i] if val(i, j) is not None]) for i in range(20)] if kept else []
        if None in true or len(plac) != 20:
            ep_bad.append(f"{dim}: incomplete pairs")
            continue
        diff = [t - q for t, q in zip(true, plac)]
        out = {"true_mean": float(np.mean(true)), "placebo_mean": float(np.mean(plac)), "placebo_ci95": bootstrap_ci(plac),
               "diff_mean": float(np.mean(diff)), "diff_ci95": bootstrap_ci(diff), "sign_flip_p": sign_flip_p(diff),
               "discordant": int(sum(abs(x) > 1e-12 for x in diff))}
        dims_out[dim] = out
        a = pf.get(dim, {})
        if not (close(a.get("true_mean"), out["true_mean"]) and close(a.get("placebo_mean"), out["placebo_mean"])
                and close(a.get("diff", {}).get("mean"), out["diff_mean"]) and a.get("diff", {}).get("n") == 20
                and ci_close(a.get("placebo_ci95"), out["placebo_ci95"]) and ci_close(a.get("diff", {}).get("ci95"), out["diff_ci95"])
                and close(a.get("diff", {}).get("sign_flip_p"), out["sign_flip_p"], P_TOL)):
            ep_bad.append(dim)
    f = dims_out.get("func")
    if f:
        lo, hi = f["placebo_ci95"]
        verdict = "substantial floor" if f["placebo_mean"] >= 0.30 and lo >= 0.20 else ("negligible floor" if hi <= 0.15 else "intermediate floor")
        inconclusive = f["discordant"] < 5 or parse_fail > 0.10 * 2 * sum(1 for k in keys if k[0] == PRIMARY)
        lo_d, hi_d = f["diff_ci95"]
        equiv = abs(f["diff_mean"]) <= 0.05 and lo_d >= -0.05 and hi_d <= 0.05
        a = pf.get("func", {})
        if a.get("verdict") != verdict or a.get("discordant_prompts") != f["discordant"] or an.get("primary_inconclusive") != inconclusive \
                or a.get("equivalent_within_0.05") != equiv or a.get("dropped") != dropped.get(PRIMARY):
            ep_bad.append("func: verdict, discordant count, inconclusive, equivalence or dropped")
        if an.get("primary_seeds_used") != seeds or an.get("primary_seed_fallback") != (seeds == [1]):
            ep_bad.append("seed labelling")
        if an.get("call_errors") != len(errors):
            ep_bad.append("call error count")
        rec["primary_endpoint"] = f["diff_mean"]
        rec["primary_endpoint_ci95"] = f["diff_ci95"]
        rec["floor"] = f["placebo_mean"]
        rec["floor_ci95"] = f["placebo_ci95"]
        rec["verdict"] = verdict
        rec["discordant_prompts"] = f["discordant"]
        rec["seeds_used"] = seeds
        rec["inconclusive"] = inconclusive
    rec["dims"] = dims_out
    check("primary endpoint and secondary dimensions recomputed from progress records", not ep_bad and bool(f),
          f"means exact to {EXACT}, intervals within {CI_TOL}, p within {P_TOL}; problems: {ep_bad}")

    # SBERT summaries in the analysis, from sbert.json values.
    s = sb.get(PRIMARY, {})
    asb = an.get("sbert_primary", {})
    sbert_bad = []
    if s:
        dshift = np.array(s["true"]) - np.array(s["placebo_shifts"])
        dall = np.array(s["true"]) - np.array(s["placebo_all"])
        for key, arr in (("shifts", dshift), ("all_partners", dall)):
            if not close(asb.get(key, {}).get("mean"), float(arr.mean())) or not ci_close(asb.get(key, {}).get("ci95"), bootstrap_ci(arr)):
                sbert_bad.append(key)
        for key, arr in (("true_mean", s["true"]), ("placebo_all_mean", s["placebo_all"]), ("placebo_shifts_mean", s["placebo_shifts"])):
            if not close(asb.get(key), float(np.mean(arr))):
                sbert_bad.append(key)
        rec["sbert_primary_diff"] = float(dshift.mean())
    pooled = np.concatenate([np.array(sb[n]["true"]) - np.array(sb[n]["placebo_all"]) for n in FILES])
    cluster = {}
    for n in FILES:
        for i, r in enumerate(rows[n]):
            cluster.setdefault(r["prompts"].strip(), []).append(sb[n]["true"][i] - sb[n]["placebo_all"][i])
    ap = an.get("pooled", {}).get("sbert_all_partners", {})
    if not close(ap.get("mean"), float(pooled.mean())) or ap.get("pairs") != len(pooled) or ap.get("clusters") != len(cluster):
        sbert_bad.append("pooled")
    rec["sbert_pooled"] = {"mean": float(pooled.mean()), "pairs": int(len(pooled)), "clusters": len(cluster)}
    check("sbert: analysis summaries recomputed from sbert.json", not sbert_bad, str(sbert_bad))

    # Agreement between local and released scores on true pairs.
    ag_bad, agree = [], {}
    col = {"func": "obels_functional_equivalence", "dom": "obels_domain_type_equivalence", "judge": "llm_judge_similarity"}
    for dim, c in col.items():
        dd = dims_out.get(dim)
        if not dd:
            continue
        local = [np.mean([x[dim] for x in score[(i, i)]]) for i in range(20)]
        rel = [float(r[c]) for r in rows[PRIMARY]]
        out = {"local_mean": float(np.mean(local)), "released_mean": float(np.mean(rel)),
               "mean_abs_diff": float(np.mean(np.abs(np.array(local) - np.array(rel)))),
               "spearman": float(spearmanr(local, rel).statistic)}
        agree[dim] = out
        a = an.get("agreement_true_pairs", {}).get(dim, {}).get(PRIMARY, {})
        if not all(close(a.get(k), v) for k, v in out.items()) or a.get("n") != 20:
            ag_bad.append(dim)
    rec["agreement"] = agree
    check("agreement: local versus released scores on true pairs", not ag_bad and bool(agree), str(ag_bad))
    return {"passed": all(c["ok"] for c in checks), "checks": checks, "recomputed": rec}


def corruptions(d):
    """Each planted corruption must make validate() fail."""
    def swap_rows(x):
        r = x["rows"][PRIMARY]
        r[0], r[1] = r[1], r[0]

    def reorder_sbert(x):
        t = x["sbert"][PRIMARY]["true"]
        t[2], t[5] = t[5], t[2]

    def reorder_progress_ids(x):
        a, b = x["progress"][0], x["progress"][4]
        a["i"], b["i"] = b["i"], a["i"]

    def score_change(x):
        p = next(p for p in x["progress"] if p["kind"] == "placebo")
        p["obels"]["obels_functional_equivalence"] = round(1.0 - p["obels"]["obels_functional_equivalence"], 1)

    def judge_change(x):
        x["progress"][1]["judge"] = 0.9 if x["progress"][1]["judge"] != 0.9 else 0.1

    def endpoint_change(x):
        x["analysis"]["primary_file"]["dims"]["func"]["diff"]["mean"] += 0.01

    def drop_record(x):
        x["progress"].pop(7)

    def add_partner(x):
        extra = copy.deepcopy(x["progress"][0])
        extra.update(j=5, kind="placebo")
        x["progress"].append(extra)

    def label_flip(x):
        p = next(p for p in x["progress"] if p["kind"] == "true")
        p["kind"] = "placebo"

    def verdict_flip(x):
        x["analysis"]["primary_file"]["dims"]["func"]["verdict"] = "negligible floor"

    def hash_change(x):
        x["hashes"]["DD16-local"] = "0" * 64

    def released_score_change(x):
        x["rows"]["FEDWEB13-GPT4"][3]["obels_functional_equivalence"] = "0.1"

    def kept_partner_change(x):
        x["sbert"][PRIMARY]["kept_partners"]["0"] = [3, 7]

    def dev_leak(x):
        x["progress"][0]["file"] = "SESSION14-GPT4-0shot"

    tests = [("reorder: swap two released rows of the primary file", swap_rows),
             ("reorder: swap two SBERT true values", reorder_sbert),
             ("reorder: swap the prompt index of two progress records", reorder_progress_ids),
             ("score change: one wrong-trace E_func", score_change),
             ("score change: one judge score", judge_change),
             ("score change: primary endpoint in the analysis", endpoint_change),
             ("score change: one released E_func cell", released_score_change),
             ("membership change: drop one pair", drop_record),
             ("membership change: add a non-protocol partner", add_partner),
             ("membership change: drop a kept partner", kept_partner_change),
             ("membership change: a development file enters the cohort", dev_leak),
             ("label flip: true pair labelled wrong-trace", label_flip),
             ("label flip: floor verdict", verdict_flip),
             ("hash change: one input CSV", hash_change)]
    out = []
    for name, fn in tests:
        x = copy.deepcopy(d)
        fn(x)
        res = validate(x)
        out.append({"name": name, "rejected": not res["passed"],
                    "failed_checks": [c["name"] for c in res["checks"] if not c["ok"]]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = load(a.run_id)
    res = validate(d)
    tests = corruptions(d)
    run = f"results/runs/{a.run_id}"
    inputs = {f"{run}/{f}": sha256(os.path.join(PKG, run, f)) for f in sorted(os.listdir(os.path.join(PKG, run)))
              if f.endswith((".json", ".jsonl"))}
    inputs.update({f"released/{n}": h for n, h in d["hashes"].items()})
    record = {"validator": "validate/validate_floor.py", "label": "separately implemented local validation",
              "run_id": a.run_id, "analysis_file": d["analysis_file"], "inputs": inputs,
              "receipts_checked": len(d["receipts"]),
              "passed": res["passed"] and all(t["rejected"] for t in tests),
              "checks": res["checks"], "corruption_tests": tests, "recomputed": res["recomputed"],
              "not_checked": ["SBERT embeddings are not recomputed here (model inference); the clean rerun recomputes them in a fresh process"]}
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "failed": [c["name"] for c in res["checks"] if not c["ok"]],
                      "not_rejected": [t["name"] for t in tests if not t["rejected"]],
                      "primary_endpoint": res["recomputed"].get("primary_endpoint")}, indent=1))
    sys.exit(0 if record["passed"] else 1)


if __name__ == "__main__":
    main()
