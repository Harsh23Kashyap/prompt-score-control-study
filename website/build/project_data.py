"""Write public/data.json from validated results only. Fails if a validation did not pass or a package input changed
since it was validated."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "data.json")
RUN = os.path.join("results", "runs", "run1")
FILE = "SESSION14-GPT4"
DIMS = ("func", "dom", "sem", "ent", "judge")
ANALYSIS = "analysis-2.json"
# AMENDMENT-2: the calibration on eight released SESSION14 files, its validated analysis and its clean rerun.
AMEND2 = os.path.join("results", "runs", "amend2-run1", "analysis-1.json")
AMEND2_FILES = ("S14-gpt4o-ICL-headline", "S14-gemma3-4b-FT", "S14-gpt4o-0shot", "S14-gemma3-4b-ICL",
                "S14-vis0.2", "S14-vis0.4", "S14-vis0.6", "S14-vis0.8")
# One meta file per block run (A; B; C); the scorer settings must agree across them.
META = ("meta-1796761948.json", "meta-1796800566.json", "meta-1796813942.json")
OBELS = {"func": "obels_functional_equivalence", "dom": "obels_domain_type_equivalence",
         "sem": "obels_semantic_equivalence", "ent": "obels_entity_granularity_tolerance"}


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_validations():
    """Every validation passed and every package-relative input still has the hash it was validated with. Inputs
    outside the package (the authors' released CSVs, the SBERT weights) are named in the record and checked there."""
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert names, "no validation results"
    # A failed record stays in results/; it is skipped only when validation-disposition.json names a passing
    # record that supersedes it and the amendment that explains why (AMENDMENT-3).
    disp_path = os.path.join(PKG, "results", "validation-disposition.json")
    superseded = {i["record"]: i for i in (load("results/validation-disposition.json")["superseded"] if os.path.exists(disp_path) else [])}
    checked = []
    for name in names:
        rec = load(os.path.join("results", name))
        if rec["passed"] is not True and name in superseded:
            by = superseded[name]
            assert by["superseded_by"] in names and load(os.path.join("results", by["superseded_by"]))["passed"] is True, \
                f"{name}: superseding record did not pass"
            assert os.path.exists(os.path.join(PKG, by["amendment"])), f"{name}: {by['amendment']} missing"
            continue
        assert rec["passed"] is True, f"{name} did not pass"
        # An AMENDMENT-2 record names its run and the producer analysis it was compared with; that file must exist.
        if rec.get("amendment") == "AMENDMENT-2.md":
            ana = rec.get("producer_analysis_compared")
            assert ana and os.path.exists(os.path.join(PKG, "results", "runs", rec["run_id"], ana)), f"{name}: compared analysis missing"
            continue
        # A record without an inputs map (the pooled check) names the analysis file it rebuilt; it must be this one.
        if "inputs" not in rec:
            assert rec.get("analysis_file") == ANALYSIS, f"{name} checked {rec.get('analysis_file')}, not {ANALYSIS}"
        for rel, digest in rec.get("inputs", {}).items():
            path = os.path.join(PKG, rel)
            if rel.startswith("released/") or not os.path.exists(path) and "/" not in rel:
                continue
            assert sha256(path) == digest, f"{rel} changed after {name}"
            checked.append(rel)
    return names, sorted(set(checked))


def mean(xs):
    # Rounded so a mean of three 0.1 steps reads 0.8, not 0.8000000000000002; 10 places keeps every comparison exact.
    return round(sum(xs) / len(xs), 10)


def score(rec, dim):
    return rec["judge"] if dim == "judge" else rec["obels"][OBELS[dim]]


def build():
    validations, checked = check_validations()
    rerun = load("results/rerun.json")
    assert rerun["matched"] is True, "clean rerun did not match"
    assert load("results/rerun-blockB-detail.json")["matched"] is True, "block B clean rerun did not match"
    assert load("results/rerun-amend2-disposition.json")["matched"] is True, "AMENDMENT-2 clean rerun did not match"
    amend2 = load(AMEND2)
    assert sorted(amend2["files"]) == sorted(AMEND2_FILES), "AMENDMENT-2 files differ from the site's list"
    a2_val = load("results/amend2-a3-validation.json")
    assert a2_val["passed"] is True and a2_val.get("producer_analysis_compared") == "analysis-1.json", "AMENDMENT-2 analysis not validated"
    claims = load("claims.json")["claims"]
    analysis = load(os.path.join(RUN, ANALYSIS))
    sbert = load(os.path.join(RUN, "sbert.json"))[FILE]
    baseline = load(os.path.join(RUN, "baseline.json"))[FILE]
    metas = [load(os.path.join(RUN, m)) for m in META]
    keys = ("model", "model_digest", "options", "judge_template_sha256", "obels_template_sha256")
    assert all({k: m[k] for k in keys} == {k: metas[0][k] for k in keys} for m in metas), "blocks used different scorer settings"
    meta = metas[0]
    pooled = load("results/pooled-validation.json")
    assert pooled["passed"] is True and pooled["analysis_file"] == ANALYSIS, "pooled check did not pass on this analysis"
    assert abs(pooled["pooled"]["func"]["mean"] - analysis["pooled"]["func"]["mean"]) < 1e-12, "pooled mean differs from the analysis"
    progress = [json.loads(line) for line in open(os.path.join(PKG, RUN, "progress.jsonl"))]
    source = json.load(open(os.path.join(HERE, "cases-source.json")))
    assert source["scores_source"]["sha256"] == baseline["file_sha256"], "released scores are not the file the baseline read"

    cases = []
    for c in source["cases"]:
        i = c["i"]
        true = sorted((r for r in progress if r["file"] == FILE and r["i"] == i and r["kind"] == "true"), key=lambda r: r["seed"])
        wrong = [r for r in progress if r["file"] == FILE and r["i"] == i and r["kind"] == "placebo"]
        seeds = sorted({r["seed"] for r in true})
        assert seeds == analysis["primary_seeds_used"], f"case {i}: seeds {seeds} differ from the analysis"
        partners = sorted({r["j"] for r in wrong})
        assert len(wrong) == len(partners) * len(seeds), f"case {i}: expected one wrong-trace record per partner and seed"
        assert partners == sorted(sbert["kept_partners"][str(i)]), f"case {i}: partners differ between SBERT and the LLM scorer"
        by_seed = lambda rows, d: [score(r, d) for r in sorted(rows, key=lambda r: r["seed"])]
        cases.append({
            "i": i,
            "prompt": c["prompt"],
            "domains": c["domains"],
            "released": c["released"],
            "local_true": {d: mean(by_seed(true, d)) for d in DIMS},
            "local_true_seeds": {d: by_seed(true, d) for d in DIMS},
            "wrong": [{"j": j, **{d: mean(by_seed([r for r in wrong if r["j"] == j], d)) for d in DIMS},
                       "seeds": {d: by_seed([r for r in wrong if r["j"] == j], d) for d in DIMS}} for j in partners],
            "sbert_true": sbert["true"][i],
            "sbert_wrong_mean": sbert["placebo_shifts"][i],
        })
    # The per-prompt means rebuild the analysis means, so the bench and the claims read one set of numbers.
    for d in DIMS:
        t = mean([c["local_true"][d] for c in cases])
        w = mean([mean([x[d] for x in c["wrong"]]) for c in cases])
        assert abs(t - analysis["primary_file"]["dims"][d]["true_mean"]) < 1e-9, f"{d}: true mean differs from the analysis"
        assert abs(w - analysis["primary_file"]["dims"][d]["placebo_mean"]) < 1e-9, f"{d}: wrong-trace mean differs from the analysis"

    dims = analysis["primary_file"]["dims"]
    summary = {
        "file": FILE,
        "prompts": len(cases),
        "wrong_pairs": sum(len(c["wrong"]) for c in cases),
        "scored_records": analysis["calls_merged"],
        "seeds_used": analysis["primary_seeds_used"],
        "dims": {d: {"true_mean": dims[d]["true_mean"], "wrong_mean": dims[d]["placebo_mean"], "wrong_ci95": dims[d]["placebo_ci95"],
                     "diff_mean": dims[d]["diff"]["mean"], "diff_ci95": dims[d]["diff"]["ci95"], "sign_flip_p": dims[d]["diff"]["sign_flip_p"]}
                 for d in DIMS},
        "sbert": {"true_mean": analysis["sbert_primary"]["true_mean"], "wrong_mean": analysis["sbert_primary"]["placebo_shifts_mean"],
                  "diff_mean": analysis["sbert_primary"]["shifts"]["mean"], "diff_ci95": analysis["sbert_primary"]["shifts"]["ci95"]},
        # Per-file matched vs mismatched functional advantage from the second implementation, and the pooled value it rebuilt.
        "files": [{"file": f, "func_diff": v["func"]["diff"], "func_diff_ci95": v["func"]["diff_ci95"], "n": v["func"]["n"]}
                  for f, v in pooled["per_file"].items()],
        # The pooled interval is the analysis file's (claim C8); the second implementation's own bootstrap differs in the third decimal.
        "pooled_func": {"mean": analysis["pooled"]["func"]["mean"], "ci95": analysis["pooled"]["func"]["ci95"],
                        "rows": analysis["pooled"]["func"]["pairs"], "clusters": analysis["pooled"]["func"]["clusters"]},
        "released_means": {k: v["ours"] for k, v in baseline["means"].items()},
        "reported_means": {k: v["reported"] for k, v in baseline["means"].items()},
        "agreement": {d: {k: analysis["agreement_true_pairs"][d][FILE][k] for k in ("local_mean", "released_mean", "spearman", "mean_abs_diff")}
                      for d in ("func", "judge", "dom")},
    }
    # Local floor and matched-pair means per AMENDMENT-2 file, the pooled floor and the calibration (claims C20 to C22).
    summary["calibration"] = {
        "files": [{"file": f, "released_true_func": amend2["files"][f]["released_true_mean"]["func"],
                   "local_true_func": amend2["files"][f]["local_true_mean"]["func"],
                   "floor_func": amend2["files"][f]["floor"]["func"]["mean"], "floor_func_ci95": amend2["files"][f]["floor"]["func"]["ci95"],
                   "n": amend2["files"][f]["n_prompts"]["func"]} for f in AMEND2_FILES],
        "pooled_floor_func": {k: amend2["pooled_floor_func"][k] for k in ("mean", "ci95", "prompts", "files")},
        "paper_2pct_released_func": amend2["beside_paper_2pct"]["paper_2pct_released_func"],
        "spearman": amend2["calibration_primary"]["spearman"], "spearman_ci95": amend2["calibration_primary"]["spearman_ci95"],
        "pairs": amend2["calibration_primary"]["pairs"], "verdict": amend2["calibration_primary"]["verdict"],
        "transfer": {k: amend2["released_scale_floor_transfer"][k] for k in ("estimate", "ci95")},
    }
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
        "summary": summary,
        "cases": cases,
        "scorer": {"model": meta["model"], "model_digest": meta["model_digest"], "options": meta["options"],
                   "judge_template_sha256": meta["judge_template_sha256"], "obels_template_sha256": meta["obels_template_sha256"]},
        "sources": {"traces": source["trace_source"], "scores": source["scores_source"], "redaction": source["redaction"]},
        "validations": validations,
        "inputs_checked": checked,
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    return data


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, PKG), "cases", len(data["cases"]), "sha256", data["data_sha256"][:12])


if __name__ == "__main__":
    main()
