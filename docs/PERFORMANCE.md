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
