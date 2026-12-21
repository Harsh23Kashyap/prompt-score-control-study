"""Second independent validator: recomputes every SBERT number of a run from the released text pairs.

The paper scores a reconstruction by the cosine similarity of all-MiniLM-L6-v2 embeddings of the
original and the reconstructed prompt. This file embeds the text with plain transformers (BERT
encoder, mean pooling over the attention mask, L2 normalisation, 256-token truncation as in the
model's sentence_bert_config.json), not through sentence-transformers and not through the producer
code, then rebuilds the true and wrong-trace SBERT values, the near-topic partner sets and the
analysis summaries from PROTOCOL.md, and compares them with what the run wrote. Planted corruptions
of the inputs must make it fail.

Usage (model inference, so through prt heavy):
  python validate/validate_sbert.py --run-id run1 --out results/sbert-validation.json
"""
import argparse
import copy
import csv
import hashlib
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(PKG, "private", "upstream", "wra", "prompt_reconstruction", "results")
MODEL_DIR = "../../cache/models/sentence-transformers-all-MiniLM-L6-v2-1110a24"
MODEL_SHA = "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
S14 = "GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/"
MAIN = "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/"
# Paths and sha256 values from FEASIBILITY.md.
FILES = {
    "SESSION14-GPT4": (S14 + "results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
                       "0f424df9187c09308b29b7122365d7bc422357ab656075ca962d219738a477bf"),
    "SESSION14-local": (S14 + "results_reconstructed_Evaluation Set - SESSION14-GR-local.csv",
                        "9008a859af34aafb98021a85235a733bea214395bbfb35025947054ab05192b5"),
    "FEDWEB13-GPT4": (MAIN + "results_reconstructed_Evaluation Set - FEDWEB13-GR-GPT4.csv",
                      "9cc7cbca1d35f1db061cbba94235f04ad3e8ae64ca54246bdc5b66e28c8dcc9c"),
    "FEDWEB13-local": (MAIN + "results_reconstructed_Evaluation Set - FEDWEB13-GR-local.csv",
                       "b3e2ba54b6c58502afa507d2b4ce8b8a5ec5a34516aa040980b4ad01048b780c"),
    "DD16-GPT4": (MAIN + "results_reconstructed_Evaluation Set - DD16-GR-GPT4.csv",
                  "87a677486ee3e2a52a99886cd75a7ef718c21ccab279e1903f58d870c51ab6e1"),
    "DD16-local": (MAIN + "results_reconstructed_Evaluation Set - DD16-GR-local.csv",
                   "273702ac427b28cd8987056d3f444847f8af74ed9af9fbeba13b00650c420008"),
}
PRIMARY = "SESSION14-GPT4"
PRIMARY_SHIFTS, SECONDARY_SHIFTS, NEAR_TOPIC = (3, 7, 13), (3, 7), 0.6
TOL, CI_TOL = 1e-5, 0.02


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Embedder:
    """all-MiniLM-L6-v2 by hand: tokens, BERT, masked mean, unit length. One text per call, cached."""

    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
        self.model = AutoModel.from_pretrained(MODEL_DIR, local_files_only=True).eval()
        self.cache = {}

    def __call__(self, text):
        if text not in self.cache:
            torch = self.torch
            enc = self.tok(text, truncation=True, max_length=256, return_tensors="pt")
            with torch.no_grad():
                hidden = self.model(**enc).last_hidden_state[0]
            mask = enc["attention_mask"][0].unsqueeze(-1).float()
            v = (hidden * mask).sum(0) / mask.sum().clamp(min=1e-9)
            v = v / v.norm().clamp(min=1e-12)
            self.cache[text] = v.numpy().astype(np.float64)
        return self.cache[text]


def bootstrap_ci(x, reps=10000, seed=0):
    x = np.asarray(x, float)
    idx = np.random.default_rng(seed).integers(0, len(x), size=(reps, len(x)))
    m = x[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def load(run_id):
    run = os.path.join(PKG, "results", "runs", run_id)
    d = {"rows": {}, "hashes": {}}
    for name, (rel, _) in FILES.items():
        p = os.path.join(RESULTS, rel)
        d["hashes"][name] = sha256(p)
        with open(p, newline="", encoding="utf-8") as f:
            d["rows"][name] = list(csv.DictReader(f))
    d["model_sha"] = sha256(os.path.join(MODEL_DIR, "model.safetensors"))
    d["sbert"] = json.load(open(os.path.join(run, "sbert.json")))
    d["baseline"] = json.load(open(os.path.join(run, "baseline.json")))
    analyses = sorted(f for f in os.listdir(run) if f.startswith("analysis-"))
    d["analysis"] = json.load(open(os.path.join(run, analyses[-1]))) if analyses else {}
    d["analysis_file"] = analyses[-1] if analyses else None
    return d


def recompute(rows, emb):
    o = np.stack([emb(r["prompts"]) for r in rows])
    c = np.stack([emb(r["reconstructed_prompt"]) for r in rows])
    return o @ c.T, o @ o.T


def mean_or_none(xs):
    return float(np.mean(xs)) if xs else None


def vclose(a, b, tol=TOL):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol


def validate(d, emb):
    checks, rec = [], {"files": {}}

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    check("model weights: pinned sha256", d["model_sha"] == MODEL_SHA, d["model_sha"])
    bad = [n for n, (_, h) in FILES.items() if d["hashes"][n] != h]
    check("input hashes: six released CSVs match FEASIBILITY.md", not bad, f"mismatched: {bad}")
    check("split: sbert.json covers exactly the six evaluation files", sorted(d["sbert"]) == sorted(FILES), str(sorted(d["sbert"])))

    rel_bad, run_bad, part_bad, base_bad = [], [], [], []
    mine = {}
    for name in FILES:
        rows, s = d["rows"][name], d["sbert"].get(name, {})
        n = len(rows)
        sim, oo = recompute(rows, emb)
        shifts = PRIMARY_SHIFTS if name == PRIMARY else SECONDARY_SHIFTS
        kept = {i: [(i + k) % n for k in shifts if oo[i][(i + k) % n] < NEAR_TOPIC] for i in range(n)}
        true = [float(sim[i][i]) for i in range(n)]
        pall = [mean_or_none([float(sim[i][j]) for j in range(n) if j != i and oo[i][j] < NEAR_TOPIC]) for i in range(n)]
        pshift = [mean_or_none([float(sim[i][j]) for j in kept[i]]) for i in range(n)]
        mine[name] = {"true": true, "placebo_all": pall, "placebo_shifts": pshift}
        released = [float(r["sbert_similarity"]) for r in rows]
        dev = max(abs(a - b) for a, b in zip(true, released))
        if dev > TOL:
            rel_bad.append(f"{name}: max {dev:.2e}")
        for key, arr in mine[name].items():
            got = s.get(key, [])
            if len(got) != n or not all(vclose(a, b) for a, b in zip(arr, got)):
                run_bad.append(f"{name}/{key}")
        got_oo = np.asarray(s.get("original_cos", [[0]]), float)
        if got_oo.shape != (n, n) or np.max(np.abs(got_oo - oo)) > TOL:
            run_bad.append(f"{name}/original_cos")
        if {int(k): v for k, v in s.get("kept_partners", {}).items()} != kept:
            part_bad.append(name)
        b = d["baseline"].get(name, {}).get("sbert_recompute", {})
        if not vclose(b.get("max_abs_diff"), max(abs(a - r) for a, r in zip(true, released)), 1e-5):
            base_bad.append(name)
        rec["files"][name] = {"max_abs_diff_vs_released": dev, "true_mean": float(np.mean(true)),
                              "placebo_all_mean": float(np.mean([x for x in pall if x is not None])),
                              "placebo_shifts_mean": float(np.mean([x for x in pshift if x is not None])),
                              "partners_dropped_near_topic": sum(len(shifts) - len(v) for v in kept.values())}
    check("sbert: recomputed true values equal the released sbert_similarity column", not rel_bad,
          f"tolerance {TOL}; problems: {rel_bad}")
    check("sbert: recomputed true, wrong-trace and original-original values equal sbert.json", not run_bad,
          f"tolerance {TOL}; problems: {run_bad}")
    check("membership: near-topic partner sets follow PROTOCOL.md (shifts, cosine below 0.6)", not part_bad, str(part_bad))
    check("baseline: SBERT recompute deviation in baseline.json", not base_bad, str(base_bad))

    m = mine[PRIMARY]
    an = d["analysis"].get("sbert_primary", {})
    an_bad = []
    for key, plac in (("shifts", m["placebo_shifts"]), ("all_partners", m["placebo_all"])):
        diff = np.array(m["true"]) - np.array(plac, float)
        if not vclose(an.get(key, {}).get("mean"), float(diff.mean())):
            an_bad.append(f"{key} mean")
        ci = an.get(key, {}).get("ci95") or [None, None]
        if not all(x is not None and abs(x - y) <= CI_TOL for x, y in zip(ci, bootstrap_ci(diff))):
            an_bad.append(f"{key} ci95")
        rec[f"primary_diff_{key}"] = {"mean": float(diff.mean()), "ci95": bootstrap_ci(diff)}
    clusters = {}
    for name in FILES:
        for i, r in enumerate(d["rows"][name]):
            clusters.setdefault(r["prompts"].strip(), []).append(mine[name]["true"][i] - mine[name]["placebo_all"][i])
    pooled = [x for v in clusters.values() for x in v]
    ap = d["analysis"].get("pooled", {}).get("sbert_all_partners", {})
    if not vclose(ap.get("mean"), float(np.mean(pooled))) or ap.get("pairs") != len(pooled) or ap.get("clusters") != len(clusters):
        an_bad.append("pooled")
    rec["pooled_all_partners"] = {"mean": float(np.mean(pooled)), "pairs": len(pooled), "clusters": len(clusters)}
    rec["primary_endpoint"] = rec["primary_diff_shifts"]["mean"]
    check("analysis: SBERT summaries recomputed from independent embeddings", not an_bad, str(an_bad))
    return {"passed": all(c["ok"] for c in checks), "checks": checks, "recomputed": rec}


def corruptions(d, emb):
    def swap_reconstructions(x):
        r = x["rows"][PRIMARY]
        r[0]["reconstructed_prompt"], r[1]["reconstructed_prompt"] = r[1]["reconstructed_prompt"], r[0]["reconstructed_prompt"]

    def reorder_placebo(x):
        a = x["sbert"]["FEDWEB13-GPT4"]["placebo_all"]
        a[2], a[9] = a[9], a[2]

    def true_change(x):
        x["sbert"]["DD16-local"]["true"][4] += 0.01

    def released_change(x):
        x["rows"]["SESSION14-local"][6]["sbert_similarity"] = "0.05"

    def analysis_change(x):
        x["analysis"]["sbert_primary"]["shifts"]["mean"] += 0.01

    def drop_partner(x):
        x["sbert"][PRIMARY]["kept_partners"]["0"] = x["sbert"][PRIMARY]["kept_partners"]["0"][:-1] or [5]

    def add_partner(x):
        x["sbert"]["FEDWEB13-local"]["kept_partners"]["1"] = list(x["sbert"]["FEDWEB13-local"]["kept_partners"]["1"]) + [11]

    def label_flip(x):
        s = x["sbert"][PRIMARY]
        s["true"][3], s["placebo_shifts"][3] = s["placebo_shifts"][3], s["true"][3]

    def drop_file(x):
        x["sbert"].pop("DD16-GPT4")

    def hash_change(x):
        x["hashes"]["FEDWEB13-GPT4"] = "0" * 64

    tests = [("reorder: swap two reconstructions in the primary file", swap_reconstructions),
             ("reorder: swap two wrong-trace SBERT values", reorder_placebo),
             ("score change: one true SBERT value in sbert.json", true_change),
             ("score change: one released sbert_similarity cell", released_change),
             ("score change: primary SBERT difference in the analysis", analysis_change),
             ("membership change: drop a kept partner", drop_partner),
             ("membership change: add a non-protocol partner", add_partner),
             ("membership change: drop one evaluation file", drop_file),
             ("label flip: true and wrong-trace SBERT swapped for one prompt", label_flip),
             ("hash change: one input CSV", hash_change)]
    out = []
    for name, fn in tests:
        x = copy.deepcopy(d)
        fn(x)
        try:
            res = validate(x, emb)
            rejected, failed = not res["passed"], [c["name"] for c in res["checks"] if not c["ok"]]
        except (KeyError, TypeError, ValueError) as exc:
            rejected, failed = True, [f"validator raised {type(exc).__name__}"]
        out.append({"name": name, "rejected": rejected, "failed_checks": failed})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = load(a.run_id)
    emb = Embedder()
    res = validate(d, emb)
    tests = corruptions(d, emb)
    run = f"results/runs/{a.run_id}"
    inputs = {f"{run}/{f}": sha256(os.path.join(PKG, run, f)) for f in ("sbert.json", "baseline.json", d["analysis_file"]) if f}
    inputs.update({f"released/{n}": h for n, h in d["hashes"].items()})
    inputs["model.safetensors"] = d["model_sha"]
    record = {"validator": "validate/validate_sbert.py", "label": "separately implemented local validation",
              "run_id": a.run_id, "analysis_file": d["analysis_file"], "inputs": inputs,
              "embedding_path": "transformers AutoModel, masked mean pooling, L2 norm, max_length 256, CPU, one text per call",
              "texts_embedded": len(emb.cache),
              "passed": res["passed"] and all(t["rejected"] for t in tests),
              "checks": res["checks"], "corruption_tests": tests, "recomputed": res["recomputed"]}
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "failed": [c["name"] for c in res["checks"] if not c["ok"]],
                      "not_rejected": [t["name"] for t in tests if not t["rejected"]],
                      "primary_sbert_diff": res["recomputed"]["primary_endpoint"]}, indent=1))
    sys.exit(0 if record["passed"] else 3)


if __name__ == "__main__":
    main()
