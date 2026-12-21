"""Compare the clean rerun with the first run by the rules in PROTOCOL.md (Rerun tolerance).

Exact part (tolerance 1e-6): every number in baseline.json and sbert.json.
Local-scorer part: the rerun's trace-attributable E_func, recomputed here from its own receipts
and progress file, must lie inside the first run's 95% interval, with the same floor verdict.
The rerun directory is validated with the same independent checks as the first run.

Usage:
  python validate/compare_rerun.py --first run1 --rerun rerun1 --out results/rerun.json --commands-file results/logs/rerun1-commands.txt
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_floor as vf  # noqa: E402

TOL = 1e-6


def numeric_diffs(a, b, path=""):
    """List of (path, a, b) where two JSON trees differ beyond TOL or in structure."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{path}/{k}", a.get(k, "<absent>"), b.get(k, "<absent>")))
            else:
                out += numeric_diffs(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((path, f"len {len(a)}", f"len {len(b)}"))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += numeric_diffs(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > TOL:
            out.append((path, a, b))
    elif a != b:
        out.append((path, a, b))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", required=True)
    ap.add_argument("--rerun", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--commands-file", required=True, help="one command per line, as run")
    a = ap.parse_args()
    commands = [c.strip() for c in open(a.commands_file) if c.strip()]
    runs = os.path.join(vf.PKG, "results", "runs")
    differences, compared = [], []
    for name in ("baseline.json", "sbert.json"):
        x = json.load(open(os.path.join(runs, a.first, name)))
        y = json.load(open(os.path.join(runs, a.rerun, name)))
        compared.append(f"{name} (every field)")
        differences += [{"field": f"{name}{p}", "first": u, "rerun": v} for p, u, v in numeric_diffs(x, y)]

    first = vf.validate(vf.load(a.first))
    d2 = vf.load(a.rerun)
    second = vf.validate(d2)
    tests = vf.corruptions(d2)
    r1, r2 = first["recomputed"], second["recomputed"]
    lo, hi = r1["primary_endpoint_ci95"]
    inside = lo <= r2["primary_endpoint"] <= hi
    same_verdict = r1["verdict"] == r2["verdict"]
    compared += ["primary endpoint: trace-attributable E_func (rerun value inside the first run's 95% interval)",
                 "floor verdict (equal)"]
    if not inside:
        differences.append({"field": "primary_endpoint", "first_ci95": [lo, hi], "rerun": r2["primary_endpoint"]})
    if not same_verdict:
        differences.append({"field": "verdict", "first": r1["verdict"], "rerun": r2["verdict"]})
    rerun_valid = second["passed"] and all(t["rejected"] for t in tests)
    if not rerun_valid:
        differences.append({"field": "rerun validation", "failed": [c["name"] for c in second["checks"] if not c["ok"]]})

    per_dim = {dim: {"first": r1["dims"][dim]["diff_mean"], "rerun": r2["dims"][dim]["diff_mean"],
                     "first_floor": r1["dims"][dim]["placebo_mean"], "rerun_floor": r2["dims"][dim]["placebo_mean"]}
               for dim in r1["dims"] if dim in r2["dims"]}
    exact_scores = sum(1 for p in d2["progress"] if "error" not in p)
    first_scores = {(p["i"], p["j"], p["seed"]): (p["judge"], p["obels"]) for p in vf.load(a.first)["progress"] if "error" not in p}
    same_calls = sum(1 for p in d2["progress"] if "error" not in p
                     and first_scores.get((p["i"], p["j"], p["seed"])) == (p["judge"], p["obels"]))
    record = {
        "label": "clean rerun",
        "environment": ("fresh venv environment/.venv-rerun1 built by uv sync --frozen from the sealed uv.lock; "
                        "env -i with HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, an empty HF_HOME, PYTHONDONTWRITEBYTECODE=1 "
                        "and a fresh PYTHONPYCACHEPREFIX; new run directory, no --resume, so no receipt was reused; "
                        "a newly started Ollama server on 127.0.0.1:11435. The uv wheel cache was reused to build the venv "
                        "(about 12 GB of disk free); the SBERT weights and Ollama model are the pinned local files."),
        "first_run": a.first, "rerun": a.rerun,
        "commands": commands,
        "compared": compared,
        "excluded_fields": ["timings and timestamps in progress.jsonl and meta files", "receipt response metadata"],
        "tolerances": {"baseline.json and sbert.json": TOL,
                       "primary endpoint": f"inside the first run's 95% interval [{lo}, {hi}]",
                       "verdict": "equal"},
        "matched": not differences,
        "differences": differences[:50],
        "n_differences": len(differences),
        "primary_endpoint": {"first": r1["primary_endpoint"], "first_ci95": [lo, hi], "rerun": r2["primary_endpoint"],
                             "rerun_ci95": r2["primary_endpoint_ci95"], "first_verdict": r1["verdict"], "rerun_verdict": r2["verdict"]},
        "secondary_dims": per_dim,
        "llm_calls_identical_to_first_run": [same_calls, exact_scores],
        "rerun_validation": {"passed": rerun_valid, "checks": second["checks"], "corruption_tests": tests,
                             "calls": r2.get("calls")},
    }
    with open(os.path.join(vf.PKG, a.out), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({k: record[k] for k in ("matched", "n_differences", "primary_endpoint", "llm_calls_identical_to_first_run")}, indent=1))


if __name__ == "__main__":
    main()
