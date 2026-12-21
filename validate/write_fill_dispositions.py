"""After the AMENDMENT-4 fill: record what supersedes the two incomplete AMENDMENT-2 rerun records.

Reads results/amend2-rerun1-fill-validation.json and results/rerun-amend2-fill.json. The first records
(results/amend2-rerun1-validation.json, results/rerun-amend2.json) are never edited.
- results/validation-disposition.json gains a "superseded" entry only if the fill validation passed and
  rejected every planted corruption; a copy of the file before the change goes to private/notes/.
- results/rerun-amend2-disposition.json (new file) states the first record, the fill record and the outcome,
  whether or not the filled rerun matched.

Usage: python validate/write_fill_dispositions.py
"""
import json
import os
import shutil
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(PKG, "results")


def load(name):
    with open(os.path.join(R, name)) as f:
        return json.load(f)


def main():
    val, cmp_ = load("amend2-rerun1-fill-validation.json"), load("rerun-amend2-fill.json")
    first_val, first_cmp = load("amend2-rerun1-validation.json"), load("rerun-amend2.json")
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    val_ok = val.get("passed") is True and all(t.get("rejected") for t in val.get("corruption_tests", []))
    if val_ok:
        disp_path = os.path.join(R, "validation-disposition.json")
        shutil.copy(disp_path, os.path.join(PKG, "private", "notes", f"validation-disposition.before-amend4-{int(time.time())}.json"))
        disp = load("validation-disposition.json")
        if not any(i.get("record") == "amend2-rerun1-validation.json" for i in disp["superseded"]):
            disp["superseded"].append({
                "record": "amend2-rerun1-validation.json",
                "superseded_by": "amend2-rerun1-fill-validation.json",
                "amendment": "AMENDMENT-4.md",
                "written": now,
                "reason": ("The first validation of the AMENDMENT-2 clean rerun failed because 369 of 840 calls had no receipt: "
                           "the shared server was restarted at 11:15 IST during the rerun and the runner kept the refused calls as errors. "
                           "AMENDMENT-4 filled only the calls without a receipt with the sealed runner's --resume; the second "
                           f"implementation on the filled rerun passed {sum(c['ok'] for c in val['checks'])} of {len(val['checks'])} checks "
                           f"and rejected {sum(bool(t.get('rejected')) for t in val['corruption_tests'])} of {len(val['corruption_tests'])} "
                           "planted corruptions. The first record is kept unedited."),
            })
            with open(disp_path, "w") as f:
                json.dump(disp, f, indent=1)
    rec = {
        "written": now,
        "amendment": "AMENDMENT-4.md",
        "first_record": "rerun-amend2.json",
        "first_record_matched": first_cmp.get("matched"),
        "first_record_reason": ("incomplete rerun, not a disagreement: "
                                f"{first_cmp.get('calls_compared')} pair records in both runs, {first_cmp.get('calls_differing')} differing, "
                                f"{first_cmp.get('calls_in_one_run_only')} in one run only after the shared server restart at 11:15 IST; "
                                f"its second implementation passed: {first_val.get('passed')}"),
        "fill_record": "rerun-amend2-fill.json",
        "fill_validation": "amend2-rerun1-fill-validation.json",
        "fill_validation_passed": val_ok,
        "matched": bool(cmp_.get("matched")) and val_ok,
        "per_call_identical": cmp_.get("per_call_identical"),
        "calls_compared": cmp_.get("calls_compared"), "calls_differing": cmp_.get("calls_differing"),
        "calls_in_one_run_only": cmp_.get("calls_in_one_run_only"),
        "only_in_first": cmp_.get("only_in_first"), "only_in_rerun": cmp_.get("only_in_rerun"),
        "primary": cmp_.get("primary"),
        "pooled_floor_func": cmp_.get("pooled_floor_func"),
    }
    with open(os.path.join(R, "rerun-amend2-disposition.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("matched", "fill_validation_passed", "calls_compared", "calls_differing", "calls_in_one_run_only")}))


if __name__ == "__main__":
    main()
