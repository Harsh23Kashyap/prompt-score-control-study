"""Re-scoring of released prompt-reconstruction outputs and the wrong-trace placebo floor.

The judge and OBELS prompt templates are not copied here: the upstream repository has no license,
so `load_templates` reads them at run time from the private clone and records their sha256.
"""
import ast
import csv
import gzip
import hashlib
import json
import math
import os
import random
import re
import statistics
import time
import urllib.request

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSTREAM = os.path.join(PKG, "private", "upstream", "wra")
RESULTS = os.path.join(UPSTREAM, "prompt_reconstruction", "results")
EVAL_CODE = os.path.join(UPSTREAM, "prompt_reconstruction", "src", "utils", "utils_eval.py")

OBELS_KEYS = ["obels_functional_equivalence", "obels_domain_type_equivalence",
              "obels_semantic_equivalence", "obels_entity_granularity_tolerance"]
SCORE_KEYS = ["sbert_similarity", "llm_judge_similarity"] + OBELS_KEYS
SHORT = {"sbert_similarity": "sbert", "llm_judge_similarity": "judge",
         "obels_functional_equivalence": "func", "obels_domain_type_equivalence": "dom",
         "obels_semantic_equivalence": "sem", "obels_entity_granularity_tolerance": "ent"}

EVALUATION_FILES = {
    "SESSION14-GPT4": "GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "SESSION14-local": "GPT-Researcher/gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-local.csv",
    "FEDWEB13-GPT4": "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - FEDWEB13-GR-GPT4.csv",
    "FEDWEB13-local": "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - FEDWEB13-GR-local.csv",
    "DD16-GPT4": "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - DD16-GR-GPT4.csv",
    "DD16-local": "GPT-Researcher (DD, FedWeb)/main_gpt-4o_normal_domain_1.0_5_random_random/results_reconstructed_Evaluation Set - DD16-GR-local.csv",
}
DEVELOPMENT_FILES = {
    "SESSION14-GPT4-0shot": "GPT-Researcher/gpt-4o_normal_domain_1.0_0_random_random/results_reconstructed_Evaluation Set - SESSION14-GR-GPT4.csv",
    "SESSION14-GPT4-gemmaFT": "GPT-Researcher (DD, FedWeb)/Gemma-Finetuned/results_Evaluation Set - SESSION14-GR-GPT4_gemma_solutions.csv",
}

# Paper values: Table 2, Table 3 (0-shot) and Table 5, in SCORE_KEYS order.
REPORTED = {
    "SESSION14-GPT4": [0.492, 0.415, 0.770, 0.735, 0.520, 0.640],
    "SESSION14-local": [0.512, 0.355, 0.735, 0.745, 0.520, 0.630],
    "FEDWEB13-GPT4": [0.505, 0.305, 0.755, 0.735, 0.540, 0.695],
    "FEDWEB13-local": [0.493, 0.310, 0.750, 0.745, 0.515, 0.645],
    "DD16-GPT4": [0.453, 0.190, 0.585, 0.615, 0.430, 0.545],
    "DD16-local": [0.445, 0.180, 0.550, 0.635, 0.430, 0.515],
    "SESSION14-GPT4-0shot": [0.395, 0.295, 0.665, 0.630, 0.465, 0.615],
    "SESSION14-GPT4-gemmaFT": [0.335, 0.175, 0.510, 0.485, 0.355, 0.420],
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_path(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def load_rows(rel):
    path = os.path.join(RESULTS, rel)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for key in ("prompts", "reconstructed_prompt"):
        if rows and key not in rows[0]:
            raise ValueError(f"{rel}: no column {key}")
    return rows


def to_float(value):
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else x


def column_means(rows):
    out = {}
    for key in SCORE_KEYS:
        vals = [to_float(r.get(key)) for r in rows]
        present = [v for v in vals if v is not None]
        out[key] = {"mean": statistics.fmean(present) if present else None, "n": len(present), "missing": len(vals) - len(present)}
    return out


def printed_precision(x):
    text = repr(x)
    return len(text.split(".")[1]) if "." in text else 0


def matches_printed(mean, reported):
    if mean is None:
        return False
    return round(mean, printed_precision(reported)) == round(reported, printed_precision(reported))


def load_templates(path=EVAL_CODE):
    """Return the released judge and OBELS template strings and the sha256 of each."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("judge_prompt_template", "OBELS_PROMPT_TEMPLATE") and isinstance(node.value, ast.Constant):
                found[name] = node.value.value
    if set(found) != {"judge_prompt_template", "OBELS_PROMPT_TEMPLATE"}:
        raise ValueError("templates not found in upstream utils_eval.py")
    return {
        "judge": found["judge_prompt_template"],
        "obels": found["OBELS_PROMPT_TEMPLATE"],
        "judge_sha256": sha256_bytes(found["judge_prompt_template"].encode()),
        "obels_sha256": sha256_bytes(found["OBELS_PROMPT_TEMPLATE"].encode()),
    }


def judge_prompt(templates, original, reconstructed):
    return templates["judge"].format(original=original, reconstructed=reconstructed)


def obels_prompt(templates, triplets_a, triplets_b):
    return templates["obels"].format(triplets_a=triplets_a, triplets_b=triplets_b)


NUMBER = re.compile(r"(?<![\d.])(0(?:\.\d+)?|1(?:\.0+)?|\.\d+)(?![\d.])")


def parse_judge(reply):
    """Upstream calls float() on the whole reply; this accepts the first number in [0, 1] and reports None otherwise."""
    text = reply.strip()
    try:
        x = float(text)
        return x if 0.0 <= x <= 1.0 else None
    except ValueError:
        pass
    m = NUMBER.search(text)
    return float(m.group(1)) if m else None


def parse_obels(reply):
    """Same extraction as upstream (fenced json block, else the whole reply), with a brace-span fallback."""
    m = re.search(r"```json\s*(.*?)\s*```", reply, re.DOTALL)
    candidates = [m.group(1)] if m else []
    candidates.append(reply)
    start, end = reply.find("{"), reply.rfind("}")
    if 0 <= start < end:
        candidates.append(reply[start:end + 1])
    for text in candidates:
        try:
            scores = json.loads(text)["scores"]
            out = {k: to_float(scores.get(k[len("obels_"):])) for k in OBELS_KEYS}
            if all(v is not None and 0.0 <= v <= 1.0 for v in out.values()):
                return out
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def placebo_partners(n, shifts):
    """Partner j = (i + s) mod n for each shift s: every reconstruction serves as a placebo equally often."""
    if any(s % n == 0 for s in shifts):
        raise ValueError("a shift of 0 mod n pairs a prompt with its own reconstruction")
    return {i: [(i + s) % n for s in shifts] for i in range(n)}


class Ollama:
    def __init__(self, model, host="http://127.0.0.1:11434", temperature=0.3, num_predict=800, num_ctx=8192, timeout=600):
        if not host.startswith(("http://127.0.0.1", "http://localhost")):
            raise ValueError("local Ollama only")
        self.model, self.host, self.timeout = model, host, timeout
        self.options = {"temperature": temperature, "num_predict": num_predict, "num_ctx": num_ctx}

    def _post(self, path, payload):
        req = urllib.request.Request(self.host + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read())

    def digest(self):
        for m in self._post_get("/api/tags").get("models", []):
            if m.get("name") == self.model or m.get("model") == self.model:
                return m.get("digest")
        return None

    def _post_get(self, path):
        with urllib.request.urlopen(self.host + path, timeout=30) as resp:
            return json.loads(resp.read())

    def chat(self, prompt, seed, receipt_path=None):
        payload = {"model": self.model, "stream": False, "messages": [{"role": "user", "content": prompt}],
                   "options": dict(self.options, seed=seed)}
        started = time.time()
        resp = self._post("/api/chat", payload)
        seconds = round(time.time() - started, 3)
        text = resp.get("message", {}).get("content", "")
        if receipt_path:
            write_receipt(receipt_path, {"request": payload, "response": resp, "seconds": seconds})
        return text, seconds, resp


def write_receipt(path, record):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(record).encode())


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def paired_bootstrap(diffs, reps=10000, seed=0, clusters=None):
    """Percentile 95% interval for the mean difference; resamples clusters when given (one list per cluster)."""
    rng = random.Random(seed)
    units = clusters if clusters is not None else [[d] for d in diffs]
    flat_mean = statistics.fmean([d for u in units for d in u])
    stats = []
    for _ in range(reps):
        draw = [units[rng.randrange(len(units))] for _ in units]
        stats.append(statistics.fmean([d for u in draw for d in u]))
    stats.sort()
    return flat_mean, stats[int(0.025 * reps)], stats[int(0.975 * reps) - 1]


def sign_flip_test(diffs, reps=20000, seed=0):
    """Two-sided paired permutation test of mean difference 0 by random sign flips."""
    rng = random.Random(seed)
    observed = abs(statistics.fmean(diffs))
    hits = 0
    for _ in range(reps):
        if abs(statistics.fmean([d if rng.random() < 0.5 else -d for d in diffs])) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (reps + 1)


NEAR_TOPIC_COS = 0.6
PRIMARY_FILE = "SESSION14-GPT4"
PRIMARY_SHIFTS = (3, 7, 13)
SECONDARY_SHIFTS = (3, 7)
SEEDS_PRIMARY = (1, 2, 3)
SEEDS_SECONDARY = (1,)


def kept_partners(partners, original_cos, threshold=NEAR_TOPIC_COS):
    """Drop placebo partners whose original prompt is a near-duplicate topic of prompt i."""
    return {i: [j for j in js if original_cos[i][j] < threshold] for i, js in partners.items()}


def summarize(diffs, clusters=None, seed=0):
    m, lo, hi = paired_bootstrap(diffs, seed=seed, clusters=clusters)
    return {"mean": m, "ci95": [lo, hi], "n": len(diffs), "sign_flip_p": sign_flip_test(diffs, seed=seed)}


def floor_verdict(floor_mean, floor_ci):
    if floor_mean >= 0.30 and floor_ci[0] >= 0.20:
        return "substantial floor"
    if floor_ci[1] <= 0.15:
        return "negligible floor"
    return "intermediate floor"
