"""Check a case record exported from the site against the data it claims to come from.

Usage: python3 website/tools/check_export.py <export.json> [--data website/dist/data.json]
Exit 0 when the record's data hash, claim ids and every score match the shipped data; exit 1 otherwise.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.path.join(HERE, "..", "dist", "data.json")
DIMS = ("func", "dom", "sem", "ent", "judge")
KIND = "trace-leakage-case-record"


def problems_for(rec, data):
    out = []
    if not isinstance(rec, dict):
        return ["case record must be a JSON object"]
    if type(rec.get("schema")) is not int:
        return ["schema must be an integer"]
    ids = rec.get("claim_ids")
    if not isinstance(ids, list) or any(not isinstance(cid, str) for cid in ids):
        return ["claim_ids must be a list of strings"]
    got = rec.get("case")
    if not isinstance(got, dict) or type(got.get("i")) is not int:
        return ["case must be an object with an integer index"]
    for key in ("local_true", "local_true_seeds", "released"):
        if not isinstance(got.get(key), dict):
            return [f"case.{key} must be an object"]
    if not isinstance(got.get("wrong"), list) or any(not isinstance(w, dict) for w in got["wrong"]):
        return ["case.wrong must be a list of objects"]
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        out.append("the data file does not match its own data_sha256")
    if rec.get("schema") != 1 or rec.get("kind") != KIND:
        out.append(f"not a {KIND} (schema 1)")
        return out
    if rec.get("data_sha256") != data["data_sha256"]:
        out.append("data_sha256 differs from the shipped data")
    if rec.get("package_version") != data["package_version"]:
        out.append("package_version differs")
    known = {c["id"] for c in data["claims"]}
    ids = rec.get("claim_ids") or []
    if not ids or any(cid not in known for cid in ids):
        out.append(f"claim_ids {ids} are empty or not all in the data")
    cases = {c["i"]: c for c in data["cases"]}
    case = cases.get(rec.get("case", {}).get("i"))
    if case is None:
        return out + ["case index is not one of the shipped cases"]
    got = rec["case"]
    if got.get("prompt") != case["prompt"]:
        out.append("prompt text differs")
    if got.get("domain_count") != len(case["domains"]) or got.get("first_domains") != case["domains"][:len(got.get("first_domains", []))]:
        out.append("trace differs")
    for d in DIMS:
        if got.get("local_true", {}).get(d) != case["local_true"][d]:
            out.append(f"local true-pair {d} differs")
        if [w.get(d) for w in got.get("wrong", [])] != [w[d] for w in case["wrong"]]:
            out.append(f"wrong-trace {d} differs")
    if got.get("local_true_seeds") != case["local_true_seeds"]:
        out.append("local true-pair seed scores differ")
    if [w.get("seeds") for w in got.get("wrong", [])] != [w["seeds"] for w in case["wrong"]]:
        out.append("wrong-trace seed scores differ")
    if [w.get("j") for w in got.get("wrong", [])] != [w["j"] for w in case["wrong"]]:
        out.append("wrong-trace partners differ")
    for d in ("sbert", "judge", "func", "dom", "sem", "ent"):
        if got.get("released", {}).get(d) != case["released"][d]:
            out.append(f"released {d} differs")
    if got.get("sbert_true") != case["sbert_true"] or got.get("sbert_wrong_mean") != case["sbert_wrong_mean"]:
        out.append("SBERT values differ")
    metric = rec.get("compared_metric")
    if metric not in DIMS + ("sbert",):
        out.append(f"compared_metric {metric!r} is not a metric on the site")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--data", default=DEFAULT_DATA)
    a = ap.parse_args()
    try:
        with open(a.export) as f:
            rec = json.load(f)
        with open(a.data) as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        print(f"FAIL cannot read case record or data: {exc}")
        return 1
    found = problems_for(rec, data)
    for p in found:
        print("FAIL", p)
    case = rec.get("case") if isinstance(rec, dict) else None
    case = case.get("i") if isinstance(case, dict) else None
    metric = rec.get("compared_metric") if isinstance(rec, dict) else None
    print(f"export check {'FAIL' if found else 'PASS'}: case {case}, metric {metric}, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
