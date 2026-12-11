# Model G, independent preparation, precisely interrupted progress and transport

Baseline 3e5b423, research/update6 commit 6af3f426. This package keeps the release candidate and public branches intact.

## A — model integration and decision

`match_model=1` is the experimental raw research candidate and 2 uses its provisional calibrated baselines. The saved world selector is set on draft and propagates to all replacement rookies; earlier saves stay at 0. Headless Lab and explicit engine draft payload support all three. The normal browser draft remains on 0 pending broader evidence.

- F2-S transform is C1 at 100. The tail is smooth rather than clamped. The Weibull shape-2 trial replaces the existing flat +15 only for the exceptional trait, with 20% broad draw and a separate world/player RNG stream. Ordinary ceilings and existing exceptional, awakening and legendary technique paths remain available. Genius awakening in G no longer erases an existing >100 talent.
- Preserve the match sequence and use G weights for BB, HR and in-play contact in their current stages. Keep K expression, fatigue, running, tactical effects, park and defensive play, including calibrated expected out accounting. The G control slope is a candidate, not the final valuation of control.
- Fit the four sequential intercept offsets on fixed identical batting/pitching rosters from seeds 509/510, then test seeds 511/512. This is a one-step logit offset from observed full-match rates, not a claim of perfect league calibration.
- Natural worlds at 12 clubs and 143/120 games: 45 world-seasons across baseline, raw, and calibrated samples. Held-out 511/512 × five seasons give baseline → calibrated G: AVG .2441 → .2460; R/G 3.583 → 3.572; ERA 3.350 → 3.340; BB/PA 8.27% → 7.94%; K/PA 19.88% → 19.98%; HR/PA 2.26% → 2.19%. The highest qualified AVG .351 → .377 and the single-season HR high 38 → 44; neither reached .400 or 60 HR. Season-end effective >100: zero distinct baseline players and one calibrated-G player across these two worlds. This is an endpoint observation: not the incidence of brief in-season crossings. Controlled 100,000 drafts per model: talent >100 in 7 versus 37 players (candidate has 36 single-axis and one multiaxis). Continue with candidate 2 in the Lab. Default adoption requires broader natural cohorts and role-specific control/strikeout evaluation.

`tests/model_g_calibration.py` reproduces matched-roster fit. Compare via `PYTHONPATH=extracted python tests/simulation_lab.py world --match-model 2 --seeds 511 512 --workers 2 --years 5 --stats roster events market ratings match` (use 0 for the control). Data are in [update6-model-g-package.json](audits/update6-model-g-package.json).

## B/C — career and precise progress

New unsigned seasons default to a maintenance plan and offer an exclusive weekly maintenance, research or recovery focus. Health gates maintenance/research; research calls the existing technique engine. Recovery advances a long injury by one day per selected week and cannot clear the current day. The existing core age decline is applied to planned unsigned seasons, with up to 25% of core decline offset according to maintenance sessions. No extra club growth, play, service, salary or guarantee is created. That maintenance schedule is provisional pending independent development calibration. Farm shortcuts use existing focused practice, analysis and timed rest decisions. The annual log records preparation participation and skill change. Showing paths is not proof of fun.

Automatic mode now inspects focus status after each simulated day inside a longer action, stopping on the first roster transition or newly set injury. Manual advance retains its existing behavior. A regression forces promotion and then demotion inside the same 30-day manual advance. Automatic progress stops on day 15 and matches the saved state produced by manual daily progression to day 15. Re-entry/contract and explicit choices still stop via existing market logic.

Natural 4-seed × 12-season shortened Policy 3 careers include seed 510 entering unsigned status and signing back to a farm roster in the following season. Each offseason settlement was compared across live and restored sessions. These focus careers did not yield an actual guarantee payment. Forced integration fixtures continue to exercise guarantee settlement, retirement, repeated attempts and same-ID return. Earlier standard 10-year Policy 3 snapshots had 68 and 71 multi-year active contracts and no remaining dead guarantees. Continue searching for natural human-career guarantee receipts and add in-season event/stop cohorts.

## D — performance and correctness

Bundle the next view and snapshot in a single worker response. Persist in the existing IndexedDB transaction and keep restoration of the exact prior slots on failure. Keep explicit snapshot/export requests separately available. Remove the redundant production serialization assertion at completed season; the store still serializes at the persisted return boundary and serialization/replay are covered by CI. Worker-side computation and result transfer remain together in the action measurement, while restore, write and render are separate. Bootstrap and profiling use the existing Chromium harness. Actual iPhone performance and human gameplay remain open.

## Completed performance and additional controlled checks

Chromium at 390×844, one fresh session for each checkpoint/revision, same weekly action. For 30/50-year saves the audit selects the same first rostered player because the original focus is already retired. Import and normal autosave were exercised. Times in seconds:

| Checkpoint | Full advance old→new | Worker action + snapshot transport old→new | IndexedDB/write old→new | Import/restore old→new | UI render old→new |
| --- | --- | --- | --- | --- | --- |
| 10 years | 5.57→3.80 | 4.42→2.86 | .65→.85 | 4.48→1.39 | .005→.004 |
| 30 years | 8.07→11.49 | 6.03→9.25 | 1.70→1.94 | 3.96→4.85 | .017→.005 |
| 50 years | 13.23→11.57 | 10.66→9.08 | 2.02→2.04 | 8.18→5.86 | .004→.004 |

The original separate snapshot replies took .85/2.88/4.05 s, including their wait and transport. The new column includes that work inside one reply. The comparison is not a direct measurement of transport alone and cannot establish a uniform speedup. Host work overlapped parts of the runs. On all three checkpoints, normalized weekly browser state hashes were identical, as were all Python replay hashes (three repetitions at each age). Python median seconds were 0.77→1.44, 1.47→2.92 and 4.13→2.26 under uneven host load. These timings cannot attribute a Python speed change; use serial repeated annual profiling in the next batch. At 50 years the Worker/response path still dominates time, with compressed writes another roughly two seconds. Subsequent work should separately measure worker compute, snapshot conversion/transfer, and cross-device memory. Reproduce with `tests/browser_performance.py SITE CHECKPOINT` or `tests/archive_progress_benchmark.py` on the extracted bundles.

Controlled three-seed production-match specialists under calibrated G: contact 100→115 raised AVG .330→.349 with other ratings fixed; raising power lifted HR/PA from 2.11% to 8.75%; raising eye instead lifted BB/PA from 7.09% to 16.01%. The many strong players in this controlled case are not a natural-frequency claim. Reproduce via `tests/foundation_distribution_audit.py --match-model 2`.

An additional natural seed-509, 12-club, post-decade continuation generated three surviving guarantees for 2040. Selecting a naturally released player as the observation focus and advancing one more season confirmed the ledger's ¥128m payment. The audit changes the observation focus, not the player's skill, contract or exit draws. Reproduce via `tests/career_g_lifecycle_audit.py --guarantee seed-509-season-10.json` from the Policy 3 historical checkpoint.
