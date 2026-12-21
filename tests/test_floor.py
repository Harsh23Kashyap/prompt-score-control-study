import json
import os
import sys

import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
import floor  # noqa: E402
import run_extension  # noqa: E402


def test_parse_judge():
    assert floor.parse_judge("0.7") == 0.7
    assert floor.parse_judge(" Score: 0.45\n") == 0.45
    assert floor.parse_judge("1.0") == 1.0
    assert floor.parse_judge("no number") is None
    assert floor.parse_judge("7") is None


def test_parse_obels_fenced_and_bare():
    body = {"scores": {"functional_equivalence": 0.8, "domain_type_equivalence": 0.5,
                       "semantic_equivalence": 0.2, "entity_granularity_tolerance": 0.0}}
    fenced = "text\n```json\n" + json.dumps(body) + "\n```\nmore"
    assert floor.parse_obels(fenced)["obels_functional_equivalence"] == 0.8
    assert floor.parse_obels("prefix " + json.dumps(body))["obels_entity_granularity_tolerance"] == 0.0
    assert floor.parse_obels("```json\n{bad}\n```") is None
    body["scores"]["semantic_equivalence"] = 3
    assert floor.parse_obels(json.dumps(body)) is None


def test_partners_never_self_and_balanced():
    p = floor.placebo_partners(20, (3, 7, 13))
    assert all(i not in js for i, js in p.items())
    counts = [sum(j == k for js in p.values() for j in js) for k in range(20)]
    assert set(counts) == {3}
    with pytest.raises(ValueError):
        floor.placebo_partners(20, (20,))


def test_kept_partners_drops_near_topic():
    cos = [[1.0, 0.9, 0.1], [0.9, 1.0, 0.1], [0.1, 0.1, 1.0]]
    assert floor.kept_partners({0: [1, 2]}, cos) == {0: [2]}


def test_matches_printed():
    assert floor.matches_printed(0.492482, 0.492)
    assert floor.matches_printed(0.7200001, 0.72)
    assert not floor.matches_printed(0.4936, 0.492)
    assert not floor.matches_printed(None, 0.5)


def test_bootstrap_and_sign_flip():
    m, lo, hi = floor.paired_bootstrap([0.5] * 10)
    assert m == lo == hi == 0.5
    assert floor.sign_flip_test([0.6] * 20) < 0.001
    assert floor.sign_flip_test([0.1, -0.1] * 10) > 0.5
    m, lo, hi = floor.paired_bootstrap([], clusters=[[1.0, 1.0], [0.0]])
    assert abs(m - 2 / 3) < 1e-12 and lo <= m <= hi


def test_floor_verdict():
    assert floor.floor_verdict(0.4, [0.3, 0.5]) == "substantial floor"
    assert floor.floor_verdict(0.05, [0.0, 0.1]) == "negligible floor"
    assert floor.floor_verdict(0.2, [0.1, 0.3]) == "intermediate floor"


def test_ollama_refuses_remote_host():
    with pytest.raises(ValueError):
        floor.Ollama("m", host="http://example.org:11434")


@pytest.mark.skipif(not os.path.exists(floor.EVAL_CODE), reason="private upstream clone absent")
def test_templates_load_and_format():
    t = floor.load_templates()
    assert "{original}" in t["judge"] and "{triplets_a}" in t["obels"]
    assert "Original Prompt: A" in floor.judge_prompt(t, "A", "B")
    assert len(t["judge_sha256"]) == 64


@pytest.mark.skipif(not os.path.exists(floor.RESULTS), reason="private upstream clone absent")
def test_evaluation_files_have_twenty_rows():
    for rel in floor.EVALUATION_FILES.values():
        assert len(floor.load_rows(rel)) == 20


def test_runner_refuses_without_seal(tmp_path, monkeypatch):
    monkeypatch.setattr(run_extension, "PKG", str(tmp_path))
    with pytest.raises(SystemExit, match="no seal"):
        run_extension.refuse_unsealed()


def test_runner_refuses_changed_seal(tmp_path, monkeypatch):
    (tmp_path / "results").mkdir()
    (tmp_path / "f.txt").write_text("a")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"f.txt": "0" * 64}}))
    monkeypatch.setattr(run_extension, "PKG", str(tmp_path))
    with pytest.raises(SystemExit, match="changed"):
        run_extension.refuse_unsealed()


def test_write_json_new_refuses_overwrite(tmp_path):
    p = tmp_path / "x.json"
    run_extension.write_json_new(str(p), {"a": 1})
    with pytest.raises(FileExistsError):
        run_extension.write_json_new(str(p), {"a": 2})


@pytest.mark.skipif(not os.path.exists(floor.RESULTS), reason="private upstream clone absent")
def test_analyze_end_to_end_on_synthetic_calls(tmp_path, monkeypatch):
    import analyze
    name = "SESSION14-GPT4-0shot"
    files = {name: floor.DEVELOPMENT_FILES[name]}
    monkeypatch.setattr(floor, "EVALUATION_FILES", files)
    monkeypatch.setattr(floor, "PRIMARY_FILE", name)
    monkeypatch.setattr(analyze, "PKG", str(tmp_path))
    monkeypatch.setattr(analyze, "refuse_unsealed", lambda: None)
    out = tmp_path / "results" / "runs" / "t"
    out.mkdir(parents=True)
    n = 20
    partners = floor.placebo_partners(n, floor.PRIMARY_SHIFTS)
    cos = [[1.0 if i == j else 0.1 for j in range(n)] for i in range(n)]
    sb = {name: {"true": [0.5] * n, "placebo_all": [0.1] * n, "placebo_shifts": [0.1] * n,
                 "kept_partners": {str(i): js for i, js in partners.items()}, "original_cos": cos}}
    (out / "sbert.json").write_text(json.dumps(sb))
    scores = lambda v: {k: v for k in floor.OBELS_KEYS}
    with open(out / "progress.jsonl", "w") as f:
        for i in range(n):
            for kind, j in [("true", i)] + [("placebo", j) for j in partners[i]]:
                for seed in (1, 2, 3):
                    v = 0.8 if kind == "true" else 0.2
                    f.write(json.dumps({"file": name, "i": i, "j": j, "kind": kind, "seed": seed, "judge": v, "obels": scores(v)}) + "\n")
    monkeypatch.setattr(sys, "argv", ["analyze.py", "--run-id", "t"])
    analyze.main()
    res = json.loads((out / "analysis-1.json").read_text())
    func = res["primary_file"]["dims"]["func"]
    assert abs(func["diff"]["mean"] - 0.6) < 1e-9 and abs(func["placebo_mean"] - 0.2) < 1e-9
    assert func["verdict"] == "intermediate floor"
    assert res["primary_seeds_used"] == [1, 2, 3]
    assert res["pooled"]["func"]["clusters"] == 20
    assert abs(res["sbert_primary"]["shifts"]["mean"] - 0.4) < 1e-9
