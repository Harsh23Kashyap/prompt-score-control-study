"""The four calls of the AMENDMENT-2 clean rerun that exist in one run only.

Reads only receipts, progress files and validate_amend2 (second implementation). It
1. compares the raw reply text of every call that has a receipt in both runs,
2. lists every call with a receipt in one run only, with the first run's progress record for it,
3. masks those calls in the rerun (drops their receipts and the records that hold them) and
   recomputes the rerun with validate_amend2.validate, so both runs cover the same calls; the
   calibration and floor numbers must then equal the first run's.

Usage:
  python validate/amend2_onesided.py --out <new path>
"""
import argparse
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_amend2 as va  # noqa: E402

KEYS = ("calibration_primary", "calibration_without_development_files", "pooled_floor_func", "released_scale_floor_transfer")


def call_key(fn):
    kind, rest = fn.split("_", 1)
    name, i, j, _ = rest.rsplit("_", 3)
    return kind, name, int(i), int(j)


def summary(rec):
    out = {}
    for k in KEYS:
        v = rec.get(k) or {}
        out[k] = {f: v.get(f) for f in ("pairs", "spearman", "spearman_ci95", "verdict", "mean", "ci95", "estimate") if f in v}
    return out


def plant(rerun):
    """Planted corruption: raise the functional score in one shared true-pair OBELS reply."""
    for fn, r in sorted(rerun["receipts"].items()):
        kind, name, i, j = call_key(fn)
        txt = r["response"]["message"]["content"]
        if kind == "obels" and i == j and '"functional_equivalence": 0.8' in txt:
            r["response"]["message"]["content"] = txt.replace('"functional_equivalence": 0.8', '"functional_equivalence": 0.1', 1)
            return fn
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", default="amend2-run1")
    ap.add_argument("--rerun", default="amend2-rerun1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--plant", action="store_true", help="plant one score change in the rerun; the record must show it")
    a = ap.parse_args()

    first, rerun = va.load(a.first), va.load(a.rerun)
    planted = plant(rerun) if a.plant else None
    fr, rr = first["receipts"], rerun["receipts"]
    shared = sorted(set(fr) & set(rr))
    text_differs = [fn for fn in shared
                    if fr[fn]["response"]["message"]["content"] != rr[fn]["response"]["message"]["content"]]
    one_sided = sorted(set(fr) ^ set(rr))

    rows = []
    for fn in one_sided:
        kind, name, i, j = call_key(fn)
        holder = "first" if fn in fr else "rerun"
        other = first if holder == "rerun" else rerun
        recs = [p for p in other["progress"] if p.get("file") == name and p["i"] == i and p["j"] == j]
        present = (rr if holder == "rerun" else fr)[fn]
        parsed = (va.vf.parse_obels if kind == "obels" else va.vf.parse_judge)(present["response"]["message"]["content"])
        rows.append({"call": [kind, name, i, j], "kind": "true" if i == j else "mismatched", "receipt_in": holder,
                     "missing_run_records": [{k: p.get(k) for k in ("at", "error", "obels_seconds", "judge")} for p in recs],
                     "present_run_seconds": present.get("seconds"), "present_run_scores": parsed})

    # Mask the one-sided calls in the rerun so both runs cover the same calls.
    masked = copy.deepcopy(rerun)
    drop = {call_key(fn) for fn in one_sided if fn in rr}
    for fn in [fn for fn in one_sided if fn in rr]:
        del masked["receipts"][fn]
    # A pair whose rerun has an earlier error record loses its later --resume record; a pair scored
    # in one pass gets that record turned into an error record, as in the first run.
    has_error = {(p.get("file"), p["i"], p["j"]) for p in masked["progress"] if "error" in p}
    keep = []
    for p in masked["progress"]:
        k = (p.get("file"), p["i"], p["j"])
        hit = [kind for kind in ("obels", "judge") if (kind, *k) in drop]
        if hit and "error" not in p:
            if k in has_error:
                continue
            p = {key: v for key, v in p.items() if key not in hit}
            p["error"] = "masked: call has no receipt in the first run"
        keep.append(p)
    masked["progress"] = keep
    masked["analysis"] = None
    masked["analysis_file"] = None
    mchecks, mrec = va.validate(masked)
    fchecks, frec = va.validate(first)
    fs, ms = summary(frec), summary(mrec)
    equal = json.dumps(fs, sort_keys=True) == json.dumps(ms, sort_keys=True)

    out = {
        "label": "AMENDMENT-2 clean rerun: calls present in one run only",
        "first": a.first, "rerun": a.rerun,
        "receipts": {"first": len(fr), "rerun": len(rr), "shared": len(shared)},
        "shared_reply_text_differs": len(text_differs), "shared_reply_text_differs_list": text_differs[:20],
        "one_sided_calls": rows,
        "first_run_checks_failed": [c["name"] for c in fchecks if not c["ok"]],
        "masked_rerun_checks_failed": [c["name"] for c in mchecks if not c["ok"]],
        "first_run": fs, "rerun_masked_to_first_calls": ms,
        "masked_equals_first": equal,
        "planted_corruption": planted,
    }
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"shared": len(shared), "text_differs": len(text_differs), "one_sided": len(one_sided),
                      "masked_equals_first": equal}))


if __name__ == "__main__":
    main()
