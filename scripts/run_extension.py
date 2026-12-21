"""Sealed runner: baseline re-scoring, SBERT floor and local-judge wrong-trace floor on the evaluation cohort.

Usage (from the package root, through prt heavy):
  python scripts/run_extension.py --run-id <id> --blocks baseline,sbert,A,B,C [--host http://127.0.0.1:11435] [--resume]

Blocks, in priority order:
  baseline  re-average the six evaluation files and recompute SBERT from the released pairs
  sbert     SBERT of every true and wrong-trace pair
  A         primary file, true pair plus shifts 3, 7, 13, seed 1, local judge and OBELS
  B         primary file, same pairs, seeds 2 and 3
  C         the other five files, true pair plus shifts 3, 7, seed 1

The seal is checked first. Outputs go to results/runs/<run-id>/ and are never overwritten:
--resume continues an interrupted run by skipping calls whose receipt already exists.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import floor  # noqa: E402
from prt import integrity  # noqa: E402

SBERT_DIR = "../../cache/models/sentence-transformers-all-MiniLM-L6-v2-1110a24"
SBERT_SHA256 = "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
MODEL = "qwen2.5:7b-instruct-q4_K_M"
MODEL_DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"


def refuse_unsealed():
    seal = os.path.join(PKG, "results", "freeze.json")
    if not os.path.exists(seal):
        sys.exit("refusing to run: no seal at results/freeze.json")
    changed = integrity.check_seal(PKG)
    if changed:
        sys.exit("refusing to run: sealed files changed: " + "; ".join(changed))


def write_json_new(path, obj):
    with integrity.open_new(path) as f:
        json.dump(obj, f, indent=1)
        f.write("\n")


def sbert_matrices(model, rows):
    from sentence_transformers import util
    orig = model.encode([r["prompts"] for r in rows], convert_to_tensor=True)
    rec = model.encode([r["reconstructed_prompt"] for r in rows], convert_to_tensor=True)
    return util.pytorch_cos_sim(orig, rec).tolist(), util.pytorch_cos_sim(orig, orig).tolist()


def load_sbert():
    if floor.sha256_path(os.path.join(SBERT_DIR, "model.safetensors")) != SBERT_SHA256:
        sys.exit("SBERT weights do not match the pinned sha256")
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(SBERT_DIR, device="cpu")


def block_baseline(out, model):
    report = {}
    for name, rel in floor.EVALUATION_FILES.items():
        rows = floor.load_rows(rel)
        means = floor.column_means(rows)
        sim, _ = sbert_matrices(model, rows)
        diffs = [sim[i][i] - float(rows[i]["sbert_similarity"]) for i in range(len(rows))]
        report[name] = {
            "file": rel, "file_sha256": floor.sha256_path(os.path.join(floor.RESULTS, rel)), "rows": len(rows),
            "means": {floor.SHORT[k]: {"ours": means[k]["mean"], "n": means[k]["n"], "missing": means[k]["missing"], "reported": rep,
                                       "match": floor.matches_printed(means[k]["mean"], rep)}
                      for k, rep in zip(floor.SCORE_KEYS, floor.REPORTED[name])},
            "sbert_recompute": {"max_abs_diff": max(abs(d) for d in diffs), "mean_diff": sum(diffs) / len(diffs)},
        }
    write_json_new(os.path.join(out, "baseline.json"), report)


def block_sbert(out, model):
    report = {}
    for name, rel in floor.EVALUATION_FILES.items():
        rows = floor.load_rows(rel)
        sim, oo = sbert_matrices(model, rows)
        n = len(rows)
        shifts = floor.PRIMARY_SHIFTS if name == floor.PRIMARY_FILE else floor.SECONDARY_SHIFTS
        kept = floor.kept_partners(floor.placebo_partners(n, shifts), oo)
        report[name] = {
            "true": [sim[i][i] for i in range(n)],
            "placebo_all": [floor.mean([sim[i][j] for j in range(n) if j != i and oo[i][j] < floor.NEAR_TOPIC_COS]) for i in range(n)],
            "placebo_shifts": [floor.mean([sim[i][j] for j in kept[i]]) for i in range(n)],
            "kept_partners": kept,
            "original_cos": oo,
        }
    write_json_new(os.path.join(out, "sbert.json"), report)


def llm_pairs(block):
    """Yield (file, rows, i, j, kind, seed) for one block."""
    files = [floor.PRIMARY_FILE] if block in ("A", "B") else [f for f in floor.EVALUATION_FILES if f != floor.PRIMARY_FILE]
    seeds = {"A": (1,), "B": (2, 3), "C": floor.SEEDS_SECONDARY}[block]
    for name in files:
        rows = floor.load_rows(floor.EVALUATION_FILES[name])
        shifts = floor.PRIMARY_SHIFTS if name == floor.PRIMARY_FILE else floor.SECONDARY_SHIFTS
        partners = floor.placebo_partners(len(rows), shifts)
        for i in range(len(rows)):
            for kind, j in [("true", i)] + [("placebo", j) for j in partners[i]]:
                for seed in seeds:
                    yield name, rows, i, j, kind, seed


def block_llm(out, block, client, templates):
    progress = os.path.join(out, "progress.jsonl")
    receipts = os.path.join(out, "receipts")
    for name, rows, i, j, kind, seed in llm_pairs(block):
        tag = f"{name}_{i:02d}_{j:02d}_s{seed}"
        jr, orr = os.path.join(receipts, f"judge_{tag}.json.gz"), os.path.join(receipts, f"obels_{tag}.json.gz")
        if os.path.exists(jr) and os.path.exists(orr):
            continue
        rec = {"block": block, "file": name, "i": i, "j": j, "kind": kind, "seed": seed, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        try:
            if not os.path.exists(jr):
                text, sec, _ = client.chat(floor.judge_prompt(templates, rows[i]["prompts"], rows[j]["reconstructed_prompt"]), seed, jr)
                rec.update(judge=floor.parse_judge(text), judge_seconds=sec)
            if not os.path.exists(orr):
                text, sec, _ = client.chat(floor.obels_prompt(templates, rows[i]["original_prompt_triplets"], rows[j]["reconstructed_prompt_triplets"]), seed, orr)
                rec.update(obels=floor.parse_obels(text), obels_seconds=sec)
        except Exception as exc:  # kept, not hidden: the analysis counts failed calls
            rec["error"] = repr(exc)
        integrity.append_progress(progress, rec)
        print(json.dumps(rec), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--blocks", default="baseline,sbert,A,B,C")
    ap.add_argument("--host", default="http://127.0.0.1:11435")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    refuse_unsealed()
    out = os.path.join(PKG, "results", "runs", a.run_id)
    if os.path.exists(out) and not a.resume:
        sys.exit(f"refusing to overwrite {out}; pass --resume to continue an interrupted run")
    os.makedirs(out, exist_ok=True)
    blocks = a.blocks.split(",")
    templates = floor.load_templates()
    meta = {"run_id": a.run_id, "blocks": blocks, "host": a.host, "model": MODEL, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "judge_template_sha256": templates["judge_sha256"], "obels_template_sha256": templates["obels_sha256"], "resume": a.resume}
    llm_blocks = [b for b in blocks if b in ("A", "B", "C")]
    client = None
    if llm_blocks:
        client = floor.Ollama(MODEL, host=a.host)
        meta["model_digest"] = client.digest()
        meta["options"] = client.options
        if meta["model_digest"] != MODEL_DIGEST:
            sys.exit(f"model digest {meta['model_digest']} is not the pinned {MODEL_DIGEST}")
    write_json_new(os.path.join(out, f"meta-{int(time.time())}.json"), meta)
    model = load_sbert() if {"baseline", "sbert"} & set(blocks) else None
    for b in blocks:
        if b == "baseline" and not os.path.exists(os.path.join(out, "baseline.json")):
            block_baseline(out, model)
        elif b == "sbert" and not os.path.exists(os.path.join(out, "sbert.json")):
            block_sbert(out, model)
        elif b in ("A", "B", "C"):
            block_llm(out, b, client, templates)
    print("done", a.run_id, blocks)


if __name__ == "__main__":
    main()
