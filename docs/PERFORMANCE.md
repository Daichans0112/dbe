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
