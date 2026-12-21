# src

`floor.py`: the re-scoring library. It reads the released per-prompt CSVs, re-averages them, recomputes SBERT, builds the same-file mismatched pairs (shift partners within a file, near-topic partners dropped at original-to-original cosine 0.6 or above), calls the local scorer through Ollama on 127.0.0.1, parses judge and OBELS replies, and computes the bootstrap and sign-flip intervals.

The judge and OBELS prompt templates are not stored here. The upstream repository has no licence, so `load_templates` reads them at run time from the private clone under `private/upstream/wra` and records their sha256.

`floor.py` is sealed (`results/freeze.json`); `PYTHONPATH=../../toolkit python3 -B -m prt check-seal .` from the package root must print `PASS seal` before any run. Tests: `environment/.venv/bin/python -m pytest -q tests` from the package root.
