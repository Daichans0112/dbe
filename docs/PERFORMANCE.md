# Performance
Observed iPhone season advance: approximately 5 seconds (user report, not instrumented).
Provisional targets: day 0.2s, week 0.5s, month 1s, season 2s, save 0.5s, search 0.2s, ten seasons 15s.
- PERF-01 Measure simulation, serialization, transfer and persistence separately.
- PERF-02 Fetch world data on demand; index and paginate when needed.
- PERF-03 Optimize save serialization and transfers.
- PERF-04 Profile simulation hot paths without reducing fidelity.
- PERF-05 Lazy-load compressed images.
- PERF-06 Evaluate alternative runtimes only after profiling.
- PERF-07 Monitor long-career memory and storage.
Targets are provisional, not measured guarantees.

## r8 device feedback
User reports approximately 30 seconds to launch on iPhone (not instrumented). Prioritize cold/warm startup breakdown: service worker registration/control, runtime download/init, engine bundle loading, save restore, first render. Historical worlds must not require decades of simulation on startup; optional precomputed snapshots only after size/load benchmarking. Do not fabricate missing history.

## Startup instrumentation
Open SYSTEM on LAB or add `?perf=1` to a development URL. Startup timings are in milliseconds on `window.startupPerformance`. The restore round trip overlaps Pyodide bootstrap and Worker timings; do not sum those rows. Worker restore includes request JSON handling and Python dispatch. Cold means a fresh Chromium profile with an empty save database. Warm here means reloading in that profile after saving a new career.
- Cloud Chromium, 390 × 844 mobile viewport, localhost, fresh profile: 5,355 ms total, 4,394 ms Pyodide initialization, 348 ms engine import, 3 ms Worker restore. Same profile reload with a saved career: 3,369 ms total, 2,874 ms Pyodide initialization, 246 ms engine import, 135 ms Worker restore.
- A prior instrumentation run measured 4,081 ms cold and 3,324 ms warm. These two runs identify Pyodide initialization as the largest measured phase in this environment. Measure Safari on iPhone with empty, short and long-career saves before selecting an optimization. Use the browser waterfall to separate CDN download from WASM compilation inside runtime initialization.

## Fourth-update development samples
- At code 77d00fe, Chromium with real Worker, Service Worker, IndexedDB and CDN passed the 390/360 px smoke. Startup was 4.18/3.62 s on fresh profiles, and 3.43/8.38 s on reload. Runtime initialization varied (2.69–7.00 s for this run); concurrent workloads and network/cache state limit comparisons. These are Cloud Chromium, not iPhone measurements.
- Python 3.12, two clubs, 36/30 days, seed 42, state after 1/5/10/20 seasons: compact JSON 186/401/661/1,167 kB, restore 9.8/15.6/24.9/46.5 ms, final process peak RSS 41,416 KiB. Compact JSON is a comparable fixture; live browser formatting, IndexedDB and Worker transfer are outside this sample.
- Reproduce browser checks with `python tests/browser_smoke.py --revision 77d00fe --width 390 --width 360 --expect-cumulative --expect-recruitment --expect-lineage --expect-information` and checkpoint size with extracted engine plus `PYTHONPATH=extracted python tests/save_profile.py`. Repeat with 12 clubs, long history and iPhone Safari before giving a production bound.
- Exact code 504824c passed the 390 px browser smoke including archival revival selection. Under concurrent local full-league audits, cold/warm startup was 14.29/11.20 s and Pyodide initialization 11.93/8.87 s. These samples show why loaded and quiet-host timings cannot be treated as like-for-like comparisons.
- Standard 12-club 143/120 calendar, seed 42: compact checkpoints after 1/5/10 seasons were 1.19/2.80/4.69 MB, and CPython restores took 149/297/523 ms during concurrent workloads. Process peak RSS at 10 seasons was 122,672 KiB. This profile measures host checkpoint state after offseason; browser storage, Pyodide heap and iPhone restore remain separate.

## Phase A — performance foundation
Market coefficient calibration is deferred. Verification now has L1 production function probes, L2 integration, L3 world replay and L4 browser walk-throughs. See [commands, data formats and ZIP](PERFORMANCE_LAB.md).
Before changes, the policy-2 seed-509 standard checkpoint after 1 and 10 seasons showed very different call patterns despite the same club count and calendar. View construction alone was around 1.4/5.6 ms. Year-10 one-season cProfile showed 267 match-generator calls (same at year 1) and 1,140 achievement evaluations. Achievements accounted for 5.94 s exclusive time under concurrent load, while JSON encoder/decoder accounted for 8.91 s. The profiler durations are machine-load-sensitive. Call counts and exact next-save SHA-256 are recorded alongside them.
The Phase A engine removes repeated achievement transfer scans, redundant broad input copies and per-player dataclass conversion. It skips equivalent lineup scoring work while retaining the exact arithmetic order and tie rules. The browser Worker moves the slot map directly rather than nesting its already-serialized strings in another JSON response. Save transactions, disk format, compression codec and rollback remain as in the previous release. Do not infer iPhone performance from these host timings.
