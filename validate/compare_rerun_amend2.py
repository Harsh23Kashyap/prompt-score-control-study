"""Compare a clean rerun of AMENDMENT-2 with the first run, by the amendment's rerun tolerance.

Rule (AMENDMENT-2.md, "Rerun tolerance"): the same per-call scores, or a primary Spearman inside the
first run's interval with the same verdict. Both runs are rebuilt by validate_amend2 (second
implementation); no producer code is imported. Writes a new JSON record and never overwrites.

Usage:
  python validate/compare_rerun_amend2.py --first amend2-run1 --rerun amend2-rerun1 --out results/rerun-amend2.json \
      --commands-file results/logs/amend2-rerun1-commands.txt [--scores progress|receipts]

--scores progress (default, as first used) keys one score list per successful progress record. A run continued
with --resume writes a second record that holds only the call it repeated, so for such a run use --scores
receipts: every call is re-parsed from its own receipt and compared call by call (judge and OBELS separately).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_amend2 as va  # noqa: E402

KEYS = ("obels_functional_equivalence", "obels_domain_type_equivalence", "obels_semantic_equivalence", "obels_entity_granularity_tolerance")


def scores(d):
    out = {}
    for p in d["progress"]:
        if "error" in p:
            continue
        out[(p["file"], p["i"], p["j"])] = [p.get("judge")] + [(p["obels"] or {}).get(k) for k in KEYS]  # a kept parse failure is null
    return out


def receipt_scores(d):
    """One entry per call that has a receipt: (kind, file, i, j) -> parsed score (None when the reply did not parse)."""
    out = {}
    for n in va.AMEND_ORDER:
        rows = d["rows"].get(n)
        if not rows:
            continue
        for i in range(20):
            for j in [i] + [(i + s) % 20 for s in va.SHIFTS]:
                tag = f"{n}_{i:02d}_{j:02d}_s{va.SEED}"
                for kind in ("judge", "obels"):
                    if f"{kind}_{tag}.json.gz" not in d["receipts"]:
                        continue
                    probe = {"file": n, "i": i, "j": j, "seed": va.SEED, "error": "probe"}
                    jv, ov = va.check_receipts(probe, rows, {f"{kind}_{tag}.json.gz": d["receipts"][f"{kind}_{tag}.json.gz"]}, [])
                    out[(kind, n, i, j)] = jv if kind == "judge" else ov
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", required=True)
    ap.add_argument("--rerun", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--commands-file")
    ap.add_argument("--scores", choices=["progress", "receipts"], default="progress")
    a = ap.parse_args()
    d1, d2 = va.load(a.first), va.load(a.rerun)
    c1, r1 = va.validate(d1)
    c2, r2 = va.validate(d2)
    s1, s2 = (receipt_scores(d1), receipt_scores(d2)) if a.scores == "receipts" else (scores(d1), scores(d2))
    common = sorted(set(s1) & set(s2))
    differ = [k for k in common if s1[k] != s2[k]]
    only = sorted(set(s1) ^ set(s2))
    identical = not differ and not only and bool(common)
    p1, p2 = r1["calibration_primary"] or {}, r2["calibration_primary"] or {}
    ci = p1.get("spearman_ci95")
    inside = bool(ci) and p2.get("spearman") is not None and ci[0] <= p2["spearman"] <= ci[1]
    same_verdict = p1.get("verdict") == p2.get("verdict")
    valid = all(c["ok"] for c in c1) and all(c["ok"] for c in c2)
    matched = valid and (identical or (inside and same_verdict))
    rec = {
        "label": "clean rerun of AMENDMENT-2",
        "first_run": a.first, "rerun": a.rerun,
        "commands": open(a.commands_file).read().splitlines() if a.commands_file else [],
        "rule": "same per-call scores, or the rerun's primary Spearman inside the first run's 95% interval with the same verdict",
        "first_validation_passed": all(c["ok"] for c in c1), "rerun_validation_passed": all(c["ok"] for c in c2),
        "first_complete": r1["complete"], "rerun_complete": r2["complete"],
        "scores_from": a.scores,
        "calls_compared": len(common), "calls_differing": len(differ), "calls_in_one_run_only": len(only),
        "only_in_first": [list(k) for k in sorted(set(s1) - set(s2))][:50], "only_in_rerun": [list(k) for k in sorted(set(s2) - set(s1))][:50],
        "per_call_identical": identical,
        "primary": {"first": p1.get("spearman"), "first_ci95": ci, "first_verdict": p1.get("verdict"),
                    "rerun": p2.get("spearman"), "rerun_ci95": p2.get("spearman_ci95"), "rerun_verdict": p2.get("verdict"),
                    "rerun_inside_first_interval": inside},
        "pooled_floor_func": {"first": r1["pooled_floor_func"], "rerun": r2["pooled_floor_func"]},
        "matched": matched,
        "differences": [f"{k}: {s1[k]} vs {s2[k]}" for k in differ[:50]] + [f"only in one run: {k}" for k in only[:20]],
    }
    rec["n_differences"] = len(differ) + len(only)
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1, default=float)
    print(json.dumps({k: rec[k] for k in ("matched", "per_call_identical", "calls_compared", "calls_differing", "primary")}, indent=1, default=float))
    return 0 if matched else 1


if __name__ == "__main__":
    sys.exit(main())
