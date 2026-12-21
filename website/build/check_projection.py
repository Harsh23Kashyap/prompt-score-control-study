"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project_data  # noqa: E402

DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def walk(a, b, path, problems):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                problems.append(f"{path}/{k}: present on one side only")
            else:
                walk(a[k], b[k], f"{path}/{k}", problems)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            problems.append(f"{path}: length {len(a)} != {len(b)}")
        for n, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}/{n}", problems)
    elif a != b:
        problems.append(f"{path}: {a!r} != {b!r}")


def main():
    shipped = json.load(open(DIST))
    rebuilt = project_data.build()
    problems = []
    walk(shipped, rebuilt, "", problems)
    body = {k: v for k, v in shipped.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != shipped.get("data_sha256"):
        problems.append("data_sha256 does not match the shipped body")
    claims = {c["id"]: c for c in json.load(open(os.path.join(project_data.PKG, "claims.json")))["claims"]}
    for c in shipped["claims"]:
        src = claims.get(c["id"])
        if not src or src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    for p in problems[:40]:
        print("FAIL", p)
    print(f"projection check {'FAIL' if problems else 'PASS'}: {len(shipped['cases'])} cases, {len(shipped['claims'])} claims, "
          f"{len(problems)} differences")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
