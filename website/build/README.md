# website/build

- `project_data.py`: writes `public/data.json` from validated results only (`npm run data`, part of `npm run build`). It stops if a validation record did not pass or an input changed after validation.
- `check_projection.py`: compares every field in `dist/data.json` with `claims.json` and `results/` (`npm run check`). Expected: `projection check PASS: 20 cases, 25 claims, 0 differences`. A failed validation record is skipped only when results/validation-disposition.json names a passing record that supersedes it and an existing amendment.
- `extract_cases.py`: one-off. Wrote `cases-source.json` (the 20 headline prompts and domain traces from the MIT Hugging Face dataset at revision dd1e0a5, plus released per-prompt scores as numbers only). It needs the shared dataset cache and the private upstream clone, so it runs only where those exist; the build never calls it.
- `cases-source.json`: its output, committed.
