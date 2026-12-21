"""Sealed analysis of one run directory. Writes results/runs/<run-id>/analysis-<n>.json and never overwrites.

Usage: python scripts/analyze.py --run-id <id>
"""
import argparse
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import floor  # noqa: E402
from prt import integrity  # noqa: E402
from run_extension import refuse_unsealed  # noqa: E402

DIMS = ["func", "dom", "sem", "ent", "judge"]


def load_calls(out):
    """Merge progress lines into one record per (file, i, j, seed); a later non-null value fills a gap."""
    calls, errors = {}, 0
    path = os.path.join(out, "progress.jsonl")
    if not os.path.exists(path):
        return calls, errors
    for line in open(path):
        r = json.loads(line)
        if "error" in r:
            errors += 1
        key = (r["file"], r["i"], r["j"], r["seed"])
        slot = calls.setdefault(key, {"kind": r["kind"]})
        if r.get("judge") is not None:
            slot["judge"] = r["judge"]
        if r.get("obels"):
            for k, v in r["obels"].items():
                slot[floor.SHORT[k]] = v
    return calls, errors


def spearman(x, y):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda k: v[k])
        r = [0.0] * len(v)
        k = 0
        while k < len(order):
            m = k
            while m + 1 < len(order) and v[order[m + 1]] == v[order[k]]:
                m += 1
            for t in range(k, m + 1):
                r[order[t]] = (k + m) / 2
            k = m + 1
        return r
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return None
    return statistics.correlation(ranks(x), ranks(y))


def per_prompt(calls, name, n, kept, seeds, dim):
    """Return per-prompt (true, placebo) means for one dimension; prompts missing either side are dropped and counted."""
    out, dropped = [], 0
    for i in range(n):
        t = floor.mean([calls.get((name, i, i, s), {}).get(dim) for s in seeds])
        p = floor.mean([floor.mean([calls.get((name, i, j, s), {}).get(dim) for s in seeds]) for j in kept[i]])
        if t is None or p is None:
            dropped += 1
            continue
        out.append((i, t, p))
    return out, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    refuse_unsealed()
    out = os.path.join(PKG, "results", "runs", a.run_id)
    calls, errors = load_calls(out)
    sb = json.load(open(os.path.join(out, "sbert.json")))
    result = {"run_id": a.run_id, "call_errors": errors, "calls_merged": len(calls)}

    expected_b = 20 * (1 + len(floor.PRIMARY_SHIFTS)) * 2
    done_b = sum(1 for k, v in calls.items() if k[0] == floor.PRIMARY_FILE and k[3] in (2, 3) and "func" in v and "judge" in v)
    have_b = done_b == expected_b
    result["block_b_calls_complete"] = [done_b, expected_b]
    seeds_primary = floor.SEEDS_PRIMARY if have_b else (1,)
    result["primary_seeds_used"] = list(seeds_primary)
    result["primary_seed_fallback"] = not have_b

    kept_p = {int(k): v for k, v in sb[floor.PRIMARY_FILE]["kept_partners"].items()}
    rows_p = floor.load_rows(floor.EVALUATION_FILES[floor.PRIMARY_FILE])
    primary = {}
    for dim in DIMS:
        triples, dropped = per_prompt(calls, floor.PRIMARY_FILE, len(rows_p), kept_p, seeds_primary, dim)
        if not triples:
            primary[dim] = {"dropped": dropped, "n": 0}
            continue
        diffs = [t - p for _, t, p in triples]
        placebo = [p for _, _, p in triples]
        fl = floor.paired_bootstrap(placebo)
        primary[dim] = {"true_mean": floor.mean([t for _, t, _ in triples]), "placebo_mean": fl[0], "placebo_ci95": [fl[1], fl[2]],
                        "diff": floor.summarize(diffs), "dropped": dropped,
                        "placebo_share_of_true": fl[0] / floor.mean([t for _, t, _ in triples]) if floor.mean([t for _, t, _ in triples]) else None}
        if dim == "func":
            primary[dim]["verdict"] = floor.floor_verdict(fl[0], [fl[1], fl[2]])
            primary[dim]["discordant_prompts"] = sum(1 for d in diffs if abs(d) > 1e-9)
            ci = primary[dim]["diff"]["ci95"]
            primary[dim]["equivalent_within_0.05"] = abs(primary[dim]["diff"]["mean"]) <= 0.05 and -0.05 <= ci[0] and ci[1] <= 0.05
    prim_calls = [v for k, v in calls.items() if k[0] == floor.PRIMARY_FILE and k[3] in seeds_primary]
    expected = 20 * (1 + len(floor.PRIMARY_SHIFTS)) * len(seeds_primary)
    failed = sum(1 for v in prim_calls if "func" not in v) + sum(1 for v in prim_calls if "judge" not in v) + 2 * (expected - len(prim_calls))
    result["primary_failed_calls"] = [failed, 2 * expected]
    func = primary.get("func", {})
    result["primary_inconclusive"] = failed > 0.10 * 2 * expected or func.get("discordant_prompts", 0) < 5
    result["primary_file"] = {"file": floor.PRIMARY_FILE, "dims": primary}

    s = sb[floor.PRIMARY_FILE]
    result["sbert_primary"] = {
        "shifts": floor.summarize([t - p for t, p in zip(s["true"], s["placebo_shifts"])]),
        "all_partners": floor.summarize([t - p for t, p in zip(s["true"], s["placebo_all"])]),
        "true_mean": floor.mean(s["true"]), "placebo_all_mean": floor.mean(s["placebo_all"]), "placebo_shifts_mean": floor.mean(s["placebo_shifts"]),
    }

    pooled = {}
    for dim in DIMS:
        by_prompt = {}
        for name, rel in floor.EVALUATION_FILES.items():
            rows = floor.load_rows(rel)
            kept = {int(k): v for k, v in sb[name]["kept_partners"].items()}
            seeds = seeds_primary if name == floor.PRIMARY_FILE else floor.SEEDS_SECONDARY
            triples, _ = per_prompt(calls, name, len(rows), kept, seeds, dim)
            for i, t, p in triples:
                by_prompt.setdefault(rows[i]["prompts"].strip(), []).append(t - p)
        clusters = list(by_prompt.values())
        if clusters:
            diffs = [d for c in clusters for d in c]
            m, lo, hi = floor.paired_bootstrap(diffs, clusters=clusters)
            pooled[dim] = {"mean": m, "ci95": [lo, hi], "pairs": len(diffs), "clusters": len(clusters)}
    by_prompt = {}
    for name, rel in floor.EVALUATION_FILES.items():
        rows = floor.load_rows(rel)
        for i, (t, p) in enumerate(zip(sb[name]["true"], sb[name]["placebo_all"])):
            by_prompt.setdefault(rows[i]["prompts"].strip(), []).append(t - p)
    clusters = list(by_prompt.values())
    m, lo, hi = floor.paired_bootstrap([d for c in clusters for d in c], clusters=clusters)
    pooled["sbert_all_partners"] = {"mean": m, "ci95": [lo, hi], "pairs": sum(map(len, clusters)), "clusters": len(clusters)}
    result["pooled"] = pooled

    agreement = {}
    for name, rel in floor.EVALUATION_FILES.items():
        rows = floor.load_rows(rel)
        seeds = seeds_primary if name == floor.PRIMARY_FILE else floor.SEEDS_SECONDARY
        for dim, col in [("func", "obels_functional_equivalence"), ("judge", "llm_judge_similarity"), ("dom", "obels_domain_type_equivalence")]:
            pairs = [(floor.mean([calls.get((name, i, i, s), {}).get(dim) for s in seeds]), floor.to_float(rows[i][col])) for i in range(len(rows))]
            pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
            if pairs:
                agreement.setdefault(dim, {})[name] = {
                    "n": len(pairs), "local_mean": floor.mean([x for x, _ in pairs]), "released_mean": floor.mean([y for _, y in pairs]),
                    "mean_abs_diff": floor.mean([abs(x - y) for x, y in pairs]), "spearman": spearman([x for x, _ in pairs], [y for _, y in pairs])}
    result["agreement_true_pairs"] = agreement

    k = 1
    while os.path.exists(os.path.join(out, f"analysis-{k}.json")):
        k += 1
    with integrity.open_new(os.path.join(out, f"analysis-{k}.json")) as f:
        json.dump(result, f, indent=1)
    print(json.dumps({"primary_func": primary.get("func"), "sbert_primary": result["sbert_primary"]["shifts"]}, indent=1))


if __name__ == "__main__":
    main()
