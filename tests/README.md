# tests

`test_floor.py`: 14 unit tests. They cover the judge and OBELS reply parsers, mismatched partner construction and the near-topic drop, matching at printed precision, the bootstrap and sign-flip code, the floor verdict, refusal of a non-loopback Ollama host, template loading, the 20-row evaluation files, the runner's refusal to start without an intact seal, the no-overwrite rule, and an end-to-end analysis on synthetic calls. Run from the package root:

```
environment/.venv/bin/python -m pytest -q tests
```

Expected: `14 passed`. No model and no network are used. Two tests read the private upstream clone under `private/upstream/wra`, so the clone must be in place.
