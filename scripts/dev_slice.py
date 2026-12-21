"""Development-slice work done before the seal: baseline check, SBERT floor, local-judge rate and agreement.

Reads only the two development files (0-shot GPT-4o and Gemma 3 4B fine-tuned, SESSION14, GPT-4 traces).
Usage: python scripts/dev_slice.py <part> [--out results/dev/<name>]
  baseline   re-average released scores and recompute SBERT
  sbert      SBERT for every wrong-trace pair
  llm        local judge and OBELS on true pairs and placebo pairs (--shifts, --seeds, --limit)
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import floor  # noqa: E402

SBERT_DIR = "../../cache/models/sentence-transformers-all-MiniLM-L6-v2-1110a24"


def sbert_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(SBERT_DIR, device="cpu")


def cos(model, a, b):
    from sentence_transformers import util
    ea, eb = model.encode(a, convert_to_tensor=True), model.encode(b, convert_to_tensor=True)
    return float(util.pytorch_cos_sim(ea, eb)[0][0])


def part_baseline(out):
    model = sbert_model()
    report = {}
    for name, rel in floor.DEVELOPMENT_FILES.items():
        rows = floor.load_rows(rel)
        means = floor.column_means(rows)
        checks = {floor.SHORT[k]: {"ours": means[k]["mean"], "n": means[k]["n"], "missing": means[k]["missing"],
                                   "reported": rep, "match": floor.matches_printed(means[k]["mean"], rep)}
                  for k, rep in zip(floor.SCORE_KEYS, floor.REPORTED[name])}
        diffs = [cos(model, r["prompts"], r["reconstructed_prompt"]) - float(r["sbert_similarity"]) for r in rows]
        report[name] = {"file_sha256": floor.sha256_path(os.path.join(floor.RESULTS, rel)), "rows": len(rows), "means": checks,
                        "sbert_recompute": {"max_abs_diff": max(abs(d) for d in diffs), "mean_diff": sum(diffs) / len(diffs)}}
    json.dump(report, open(out, "x"), indent=1)
    print(json.dumps(report, indent=1))


def part_sbert(out):
    model = sbert_model()
    report = {}
    for name, rel in floor.DEVELOPMENT_FILES.items():
        rows = floor.load_rows(rel)
        n = len(rows)
        orig = model.encode([r["prompts"] for r in rows], convert_to_tensor=True)
        rec = model.encode([r["reconstructed_prompt"] for r in rows], convert_to_tensor=True)
        from sentence_transformers import util
        sim = util.pytorch_cos_sim(orig, rec).tolist()
        oo = util.pytorch_cos_sim(orig, orig).tolist()
        true = [sim[i][i] for i in range(n)]
        placebo = [sum(sim[i][j] for j in range(n) if j != i) / (n - 1) for i in range(n)]
        diffs = [t - p for t, p in zip(true, placebo)]
        near = sorted({(min(i, j), max(i, j), round(oo[i][j], 3)) for i in range(n) for j in range(n) if i != j and oo[i][j] >= 0.6})
        m, lo, hi = floor.paired_bootstrap(diffs)
        report[name] = {"true_mean": sum(true) / n, "placebo_mean": sum(placebo) / n, "diff_mean": m, "ci95": [lo, hi],
                        "diff_sd": (sum((d - m) ** 2 for d in diffs) / (n - 1)) ** 0.5,
                        "near_topic_original_pairs_cos_ge_0.6": near}
    json.dump(report, open(out, "x"), indent=1)
    print(json.dumps(report, indent=1))


def part_llm(out, model_name, shifts, seeds, limit, host):
    templates = floor.load_templates()
    client = floor.Ollama(model_name, host=host)
    os.makedirs(out, exist_ok=False)
    meta = {"host": host, "model": model_name, "digest": client.digest(), "options": client.options, "shifts": shifts, "seeds": seeds,
            "judge_template_sha256": templates["judge_sha256"], "obels_template_sha256": templates["obels_sha256"],
            "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    json.dump(meta, open(os.path.join(out, "meta.json"), "x"), indent=1)
    progress = os.path.join(out, "progress.jsonl")
    for name, rel in floor.DEVELOPMENT_FILES.items():
        rows = floor.load_rows(rel)
        n = len(rows) if limit is None else min(limit, len(rows))
        partners = floor.placebo_partners(len(rows), shifts)
        for i in range(n):
            pairs = [("true", i)] + [("placebo", j) for j in partners[i]]
            for kind, j in pairs:
                for seed in seeds:
                    tag = f"{name}_{i:02d}_{j:02d}_s{seed}"
                    jt, js, _ = client.chat(floor.judge_prompt(templates, rows[i]["prompts"], rows[j]["reconstructed_prompt"]), seed,
                                            os.path.join(out, "receipts", f"judge_{tag}.json.gz"))
                    ot, osec, _ = client.chat(floor.obels_prompt(templates, rows[i]["original_prompt_triplets"], rows[j]["reconstructed_prompt_triplets"]),
                                              seed, os.path.join(out, "receipts", f"obels_{tag}.json.gz"))
                    rec = {"file": name, "i": i, "j": j, "kind": kind, "seed": seed, "judge": floor.parse_judge(jt), "judge_seconds": js,
                           "obels": floor.parse_obels(ot), "obels_seconds": osec}
                    if kind == "true":
                        rec["released"] = {floor.SHORT[k]: floor.to_float(rows[i][k]) for k in floor.SCORE_KEYS[1:]}
                    with open(progress, "a") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["baseline", "sbert", "llm"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="qwen2.5:7b-instruct-q4_K_M")
    ap.add_argument("--shifts", default="7")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    a = ap.parse_args()
    if a.part == "baseline":
        part_baseline(a.out)
    elif a.part == "sbert":
        part_sbert(a.out)
    else:
        part_llm(a.out, a.model, [int(s) for s in a.shifts.split(",")], [int(s) for s in a.seeds.split(",")], a.limit, a.host)
