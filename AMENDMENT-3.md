# Amendment 3: how the AMENDMENT-2 second implementation pools the floor (record only)

Filed 2026-12-12 at 09:35 IST, after the first validation of amend2-run1 failed. Record only: no new local-scorer call, no change to the sealed runner or analysis (`scripts/run_amendment2.py`, `scripts/analyze_amendment2.py`, both in results/freeze-amendment-2.json), and no change to any producer number. The failing record results/amend2-validation.json is kept unedited.

## What happened

amend2-run1 finished at 09:26 IST: 420 of 420 pair records, 840 calls, 4 OBELS calls timed out and 1 OBELS reply did not parse (5 of 840, kept and not retried; at most 3 of 120 calls in any file, under the 10% rule). The sealed analysis wrote results/runs/amend2-run1/analysis-1.json at 09:31.

The second implementation, `validate/validate_amend2.py`, first stopped with an AttributeError on the unparsed reply (S14-vis0.4, pair 6 to 9, stored as `"obels": null`). Its synthetic test run had no such record. The receipt check was changed to treat a stored null as a parse failure that its receipt must repeat; nothing else changed. That run wrote results/amend2-validation.json with `"passed": false`:

- 13 of 14 checks passed. The failing check compares the producer's analysis with the second implementation: the pooled wrong-trace E_func floor is 0.37406 (producer) against 0.37425 (second implementation), and the model-based released-scale value 0.53444 against 0.53455.
- 14 of 15 planted corruptions were rejected. The 15th (a changed producer endpoint) is counted only when it fails a check that passed on the clean data, and that check had already failed.

## Cause

AMENDMENT-2 says "pooled wrong-trace E_func floor over the files used, per prompt" without saying how the values inside one prompt are weighted. The sealed analysis takes each file's per-prompt floor (the mean over that prompt's kept partners in that file) and then the mean over files. The second implementation pooled every (file, partner) value of the prompt with equal weight. With every call present the two are equal. Two wrong-trace calls are missing (S14-gemma3-4b-FT pair 0 to 7, timed out; S14-vis0.4 pair 6 to 9, unparsed), so prompts 0 and 6 have one file with a single partner, and the two weightings differ there.

## Ruling

The definition is the one the sealed analysis computes, because it was sealed before any local-scorer call on these files: per prompt, the mean over files of each file's per-prompt floor. `validate/validate_amend2.py` gains `--pooled-weighting files|values`; `files` is now the default and implements that definition separately from the producer code; `values` reproduces the failing record byte for byte (checked at 09:33 against a temporary output).

The second run of the second implementation with `files` wrote results/amend2-a3-validation.json: 14 of 14 checks passed, 15 of 15 planted corruptions rejected, and the pooled floor and released-scale value equal the producer's. results/validation-disposition.json names that record as superseding the first one, with this amendment as the reason. The first record stays in results/ and is reported.

`validate/compare_rerun_amend2.py` had the same null-reply crash in its per-call table and got the same fix before it ran on any rerun.

## Effect on claims

None on the numbers: the reported pooled floor is the sealed analysis's 0.374 (95% interval 0.328 to 0.424); the second implementation's first value, 0.374 (0.328 to 0.424), rounds to the same three decimals. FINDINGS.md states that the first validation of AMENDMENT-2 failed and why.

## Commands

- First record (failing, kept): `cd . && environment/.venv/bin/python validate/validate_amend2.py --run-id amend2-run1 --out results/amend2-validation.json --pooled-weighting values`
- Superseding record: `cd . && environment/.venv/bin/python validate/validate_amend2.py --run-id amend2-run1 --out results/amend2-a3-validation.json`
- The validator as it ran for the first record: private/notes/validate_amend2-as-run-0932.py.
