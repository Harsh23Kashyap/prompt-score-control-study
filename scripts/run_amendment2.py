"""AMENDMENT-2 runner: local scorer on seven more released SESSION14 GPT-4-trace files, true and wrong-trace pairs.

Usage (from the package root, through prt heavy):
  python scripts/run_amendment2.py --run-id amend2-run1 [--host http://127.0.0.1:11434] [--resume] [--files key,key]

Checks the protocol seal (results/freeze.json) and the amendment seal (results/freeze-amendment-2.json) first.
Outputs go to results/runs/<run-id>/ and are never overwritten; --resume skips calls whose receipts exist.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import floor  # noqa: E402
from prt import integrity  # noqa: E402
from run_extension import MODEL, MODEL_DIGEST, load_sbert, refuse_unsealed, sbert_matrices, write_json_new  # noqa: E402

AMEND_SEAL = "results/freeze-amendment-2.json"

# Run order: most varied released E_func first, so a stopped run still covers the files that calibrate best.
AMEND_FILES = {
    "S14-gemma3-4b-FT": "GPT-Researcher (DD, FedWeb)/Gemma-Finetuned/results_Evaluation Set - SESSION14-GR-GPT4_gemma_solutions.csv",
    "S14-gpt4o-0shot": "GPT-Researcher/gpt-4o_normal_domain_1.0_0_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "S14-gemma3-4b-ICL": "GPT-Researcher/Gemma-3-4b_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "S14-vis0.2": "GPT-Researcher-Utility/gpt-4o_normal_domain_0.2_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "S14-vis0.4": "GPT-Researcher-Utility/gpt-4o_normal_domain_0.4_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "S14-vis0.6": "GPT-Researcher/gpt-4o_normal_domain_0.6_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "S14-vis0.8": "GPT-Researcher/gpt-4o_normal_domain_0.8_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
}
# sha256 of each file at upstream commit bb4fccf, checked before any call.
AMEND_SHA256 = {
    "S14-gemma3-4b-FT": "177d3ed2475a10d1f47bb8652fbbae7bd1f72920e7a8a1f4adfecd0d4ae1d72f",
    "S14-gpt4o-0shot": "f8a30f6dbffa4092b6d2a7a05904c16be9c5861be17273fdbae815267cd9dcab",
    "S14-gemma3-4b-ICL": "8ca21b3bc8575a647a567aadb4b1149a7534b5a1141396afd1f79db38ca98359",
    "S14-vis0.2": "968f9f4e98d8238d98c3639f29789ddb6849d1346ba201be2bfe2948acdcf489",
    "S14-vis0.4": "130bad53990c43bbca8a1422de2d5c5fc215948f5f53de905e9e25936ad113fd",
    "S14-vis0.6": "5600ec1a3ded2b3eee9f27b824bd4519c21f3f2ecd143dcd93c07a6eaeb0ea29",
    "S14-vis0.8": "3af2f1d29b47dea68b1124bcf0c795cb907be012052367b3cf4e13367b6b714c",
}
SHIFTS = floor.SECONDARY_SHIFTS  # (3, 7)
SEED = 1


def refuse_unsealed_amendment():
    refuse_unsealed()
    if not os.path.exists(os.path.join(PKG, AMEND_SEAL)):
        sys.exit(f"refusing to run: no amendment seal at {AMEND_SEAL}")
    changed = integrity.check_seal(PKG, AMEND_SEAL)
    if changed:
        sys.exit("refusing to run: amendment-sealed files changed: " + "; ".join(changed))


def check_inputs(keys):
    headline = [r["prompts"].strip() for r in floor.load_rows(floor.EVALUATION_FILES[floor.PRIMARY_FILE])]
    out = {}
    for k in keys:
        rel = AMEND_FILES[k]
        digest = floor.sha256_path(os.path.join(floor.RESULTS, rel))
        if AMEND_SHA256 and AMEND_SHA256.get(k) != digest:
            sys.exit(f"{k}: sha256 {digest} is not the pinned {AMEND_SHA256.get(k)}")
        rows = floor.load_rows(rel)
        if [r["prompts"].strip() for r in rows] != headline:
            sys.exit(f"{k}: original prompts are not the 20 headline prompts in the same order")
        out[k] = {"file": rel, "sha256": digest, "rows": len(rows)}
    return out


def block_sbert(out, model, keys):
    report = {}
    for k in keys:
        rows = floor.load_rows(AMEND_FILES[k])
        sim, oo = sbert_matrices(model, rows)
        n = len(rows)
        kept = floor.kept_partners(floor.placebo_partners(n, SHIFTS), oo)
        report[k] = {
            "true": [sim[i][i] for i in range(n)],
            "placebo_shifts": [floor.mean([sim[i][j] for j in kept[i]]) for i in range(n)],
            "released_sbert": [floor.to_float(r["sbert_similarity"]) for r in rows],
            "kept_partners": kept,
        }
    write_json_new(os.path.join(out, "sbert.json"), report)


def pairs(keys):
    for k in keys:
        rows = floor.load_rows(AMEND_FILES[k])
        partners = floor.placebo_partners(len(rows), SHIFTS)
        for i in range(len(rows)):
            for kind, j in [("true", i)] + [("placebo", j) for j in partners[i]]:
                yield k, rows, i, j, kind


def block_llm(out, client, templates, keys):
    progress = os.path.join(out, "progress.jsonl")
    receipts = os.path.join(out, "receipts")
    for k, rows, i, j, kind in pairs(keys):
        tag = f"{k}_{i:02d}_{j:02d}_s{SEED}"
        jr, orr = os.path.join(receipts, f"judge_{tag}.json.gz"), os.path.join(receipts, f"obels_{tag}.json.gz")
        if os.path.exists(jr) and os.path.exists(orr):
            continue
        rec = {"block": "amend2", "file": k, "i": i, "j": j, "kind": kind, "seed": SEED, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        try:
            if not os.path.exists(jr):
                text, sec, _ = client.chat(floor.judge_prompt(templates, rows[i]["prompts"], rows[j]["reconstructed_prompt"]), SEED, jr)
                rec.update(judge=floor.parse_judge(text), judge_seconds=sec)
            if not os.path.exists(orr):
                text, sec, _ = client.chat(floor.obels_prompt(templates, rows[i]["original_prompt_triplets"], rows[j]["reconstructed_prompt_triplets"]), SEED, orr)
                rec.update(obels=floor.parse_obels(text), obels_seconds=sec)
        except Exception as exc:  # kept: the analysis counts failed calls
            rec["error"] = repr(exc)
        integrity.append_progress(progress, rec)
        print(json.dumps(rec), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--files", default=",".join(AMEND_FILES))
    a = ap.parse_args()
    refuse_unsealed_amendment()
    keys = a.files.split(",")
    unknown = [k for k in keys if k not in AMEND_FILES]
    if unknown:
        sys.exit(f"unknown file keys: {unknown}")
    out = os.path.join(PKG, "results", "runs", a.run_id)
    if os.path.exists(out) and not a.resume:
        sys.exit(f"refusing to overwrite {out}; pass --resume to continue an interrupted run")
    os.makedirs(out, exist_ok=True)
    inputs = check_inputs(keys)
    templates = floor.load_templates()
    client = floor.Ollama(MODEL, host=a.host)
    meta = {"run_id": a.run_id, "amendment": "AMENDMENT-2.md", "files": inputs, "shifts": list(SHIFTS), "seed": SEED, "host": a.host,
            "model": MODEL, "model_digest": client.digest(), "options": client.options, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "judge_template_sha256": templates["judge_sha256"], "obels_template_sha256": templates["obels_sha256"], "resume": a.resume}
    if meta["model_digest"] != MODEL_DIGEST:
        sys.exit(f"model digest {meta['model_digest']} is not the pinned {MODEL_DIGEST}")
    write_json_new(os.path.join(out, f"meta-{int(time.time())}.json"), meta)
    if not os.path.exists(os.path.join(out, "sbert.json")):
        block_sbert(out, load_sbert(), list(AMEND_FILES))
    block_llm(out, client, templates, keys)
    print("done", a.run_id, keys)


if __name__ == "__main__":
    main()
