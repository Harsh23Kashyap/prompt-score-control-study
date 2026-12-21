# Amendment 4: filling the calls the two clean reruns lost to a server outage (record only)

Filed 2026-12-12 at 17:30 IST. Record only: no change to a sealed file (results/freeze.json and results/freeze-amendment-2.json both unchanged), no change to the first runs (run1, amend2-run1) or their records, no new run id. The two first rerun records stay in results/ and are reported.

## What happened

- AMENDMENT-2 clean rerun, amend2-rerun1 (fresh venv environment/.venv-rerun3, empty environment, new run directory), ran 10:02 to 11:15 IST. At 11:15 the shared Ollama server at 127.0.0.1:11434 was restarted by the orchestrator, outside this package. From then on every call failed at once with `URLError(ConnectionRefusedError)` or `RemoteDisconnected`, and the runner, which keeps failures, wrote its remaining records as errors and exited 0. Result: 420 of 420 pair records, but 369 of 840 calls have no receipt (S14-vis0.4, 0.6 and 0.8: 120 calls each; S14-vis0.2: 7; S14-gemma3-4b-ICL: 2, two earlier timeouts).
- Its second implementation, results/amend2-rerun1-validation.json, failed ("judge receipt missing" on those pairs) and the comparison, results/rerun-amend2.json, reads `matched: false`: 233 pair records in both runs, 0 differing, 184 in one run only. The driver's step markers (results/logs/amend2-validate-rerun.step2.done and step3.done) were written on exit code 0 and do not mean the rerun was complete.
- Block B clean rerun, rerun2-B (fresh venv environment/.venv-rerun2), ran 13:19 to 15:31 IST: 160 of 160 pair records, 1 of 320 calls timed out (OBELS, prompt 1 against partner 8, seed 3). The sealed comparator `validate/compare_rerun_b.py` then stopped with `KeyError: 'functional_equivalence'` on that pair, before writing results/rerun-blockB.json.

## Ruling

Both runners are sealed with a `--resume` mode that skips a call whose receipt exists and calls only the missing one (`scripts/run_amendment2.py` and `scripts/run_extension.py`, block_llm: each of the two calls of a pair is made only when its receipt file is absent). A server outage is an interruption of the kind `--resume` exists for. So each rerun is continued under its own run id with `--resume`, same venv, same empty environment, same model digest check, through `prt heavy` with PRT_SHARED_MODEL=1. Checked before the fill: amend2-run1 is never resumed (AMENDMENT-2 keeps its 4 timed-out and 1 unparsed calls), and the fill touches only the rerun directories.

Consequences stated in advance:

- The 4 calls amend2-run1 kept as failures have no first-run value, so if the rerun fills them they appear "only in the rerun" and the per-call identity branch of the rerun rule cannot hold. The rule's second branch decides: the rerun's primary Spearman inside the first run's 95% interval with the same verdict.
- A resumed call writes a second progress record that holds only the call it repeated. The first comparator keyed one score list per progress record, so it would show a missing judge value as a difference. `validate/compare_rerun_amend2.py` (not sealed) gains `--scores receipts`, which re-parses every call from its receipt and compares call by call; the default stays as first used, so results/rerun-amend2.json can be rebuilt as it is. Tested before the fill: amend2-run1 against itself gives 836 calls compared, 0 differing, matched; amend2-run1 against the partial rerun gives 470 calls compared, 0 differing, 367 in one run only (366 missing in the rerun, 1 present only in the rerun).
- The sealed block B comparator runs unchanged once the timed-out call has a receipt (its per-pair merge then holds both values).

## New outputs (none overwrite an earlier file)

- results/amend2-rerun1-fill-validation.json (second implementation on the filled rerun)
- results/rerun-amend2-fill.json (comparison with `--scores receipts`)
- results/rerun-blockB.json (sealed comparator)
- results/runs/amend2-rerun1/analysis-2.json (sealed producer analysis of the filled rerun)

results/validation-disposition.json and results/rerun-disposition.json name the new records only if they pass; the reasons above go with them.

## Commands

Driver: private/notes/run_amend2_fill.sh (markers results/logs/amend2-fill.step1.done to step4.done, log results/logs/amend2-fill.log). The fill commands are logged in results/logs/amend2-rerun1-fill-commands.txt and results/logs/rerun2-B-fill-commands.txt:

- `cd <workspace>/toolkit && PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- /usr/bin/env -i <empty environment> ./environment/.venv-rerun3/bin/python ./scripts/run_amendment2.py --run-id amend2-rerun1 --host http://127.0.0.1:11434 --resume`
- `cd <workspace>/toolkit && PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- /usr/bin/env -i <empty environment> ./environment/.venv-rerun2/bin/python ./scripts/run_extension.py --run-id rerun2-B --blocks B --resume --host http://127.0.0.1:11434`

## Results so far (added 17:35 IST)

- Block B fill: 1 call, done 17:28 (255 s on the shared server). The sealed comparator then wrote results/rerun-blockB.json: clean three-seed endpoint (rerun1 block A seed 1 plus rerun2-B) 0.329 (95% interval 0.251 to 0.407), inside the first run's 0.334 (0.260 to 0.408). Its "pairs_with_any_difference" of 6 counts the filled pair (prompt 1, partner 8, seed 3) because its per-pair slot still carries the kept error text; the scores of that pair are equal.
- results/rerun-blockB-detail.json (`validate/rerun_blockB_detail.py`, progress and receipts only, no producer code): 320 calls compared, 0 missing, 5 differ (1 judge, 4 OBELS, 3 of them in E_func: true pair 12 at seed 2, 0.8 to 0.5; wrong-trace pairs 16 to 3 at seed 3, 0.8 to 0.5, and 16 to 19 at seed 2, 0.2 to 0.5), 0 receipt mismatches. Floor 0.384 (0.330 to 0.439) in both, verdict "substantial floor" in both: matched under PROTOCOL.md's rerun tolerance. Fixed-seed Ollama on Metal under shared load is therefore not call-for-call deterministic (5 of 320 calls here); one pair of runs does not measure that rate in general.
- AMENDMENT-2 fill: running (driver PID 61372, started 17:24); at 17:33, 472 of 840 receipts. The waiter private/notes/after_amend2_fill.sh (PID 66479) writes the dispositions when the driver ends.
