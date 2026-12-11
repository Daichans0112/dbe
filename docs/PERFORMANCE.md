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

### Phase B backlog
- Measure policy-2 checkpoints after 50 and 100 completed seasons, with one workload at a time and fixed replays. Resume the 30-year reference instead of regenerating the first three decades. The 100-year +20% goal remains unverified.
- Split snapshot time into Python→Pyodide, worker→main and IndexedDB codec/transaction phases. Prototype transferring a compressed buffer from a save worker with the same raw fallback and atomic storage contract. Require corrupt-save, failed-write, old-cache and multi-tab rollback checks. Keep the existing durable save frequency until these checks pass.
- Measure the remaining match/lineup hot path independently, then prototype safe scoped caching. Plan active/retired separation around immutable evidence and existing saves. Keep transitive call order, plate appearance counts, RNG and tie-by-index behavior under exact checkpoint replay. Consider a portable kernel only when profiling identifies a stable hot loop and a parity suite can cover it. No language migration in Phase A.
- Measure WORLD/MUSEUM async screens, cold/warm iPhone Safari timings, app long tasks and browser memory at mature saves. Existing long task and host peak RSS readings cannot establish mobile memory behavior.

### Isolated paired Python run
Two sequential trials per revision and checkpoint, after stopping other benchmark workloads. Standard seed 509, 12 clubs, 143/120 schedule and economy policy 2. Seconds are median wall time for the next action or full season from the named completed checkpoint. CPU time closely agreed with the wall time for the annual comparisons.

| Completed seasons | Auto slot B | Next season before → Phase A | One day before → Phase A | One week before → Phase A |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,575,827 | 11.196 → 9.692 | 0.338 → 0.266 | 0.704 → 0.619 |
| 10 | 6,482,777 | 15.684 → 12.005 | 1.134 → 0.834 | 1.404 → 1.028 |
| 30 | 17,483,933 | 20.669 → 14.308 | 3.003 → 2.080 | 2.948 → 2.306 |

Each matching next-season autosave SHA-256 was identical, including the economic branch, events, notifications and RNG state. The 30-year save contained 1,750 players and 27,967 events, versus 650 players and 975 events after year 1, with 624 active in both. The raw slot increased by about 0.55 MB per elapsed year. At the 30-year input, restore median was 0.602 → 0.316 s. Gzip remained about 3.0 s with the same payload. The paired process peak RSS was 525,600 → 435,144 KiB by the last checkpoint. These figures are neither physical database size nor browser memory.

Year-10 instrumented allocation calls fell from 7,648 to 5,739 with the same resulting save. In the cProfile runs, achievement exclusive time fell from 5.94 to 0.25 s and dataclass recursion fell from 4,986,985 calls to zero. These separate instrumented runs had different host load. Use the isolated annual trials for the speedup percentages. Match work remains the largest category. Even after these improvements one-season, ten-season and advance responsiveness targets are unmet. The extra history still grows, and year 50 is left to the resumed audit.

### L1–L3 smoke and handoff
- Production recruit sampling completed 100,000 trials in 24.7 s in a concurrently loaded host. 10,000-trial probes completed for growth plus research, health, retirement and valuation. A 50-trial market probe with synthetic credited service completed in 1.13 s on two clubs. These are throughput observations, not incidence from actual league play.
- Headless replay was checked with both the browser action path and a path in which any attempted view raises. Exact state and slot bytes match after two short seasons, including events. Also ran two independent seeds in parallel and resumed an atomic short-world checkpoint to CSV. The detailed samples and benchmark profiles are in docs/audits.

### Isolated paired Chromium run
Two sessions per revision on the 10-season reference, 390×844 desktop Chromium. Median seven-day end-to-end time 5.344 → 4.866 s, including persistence. Worker round trip 2.694 → 2.606 s and slot snapshot round trip 1.889 → 1.334 s. Read and write medians rose from 0.105/0.656 to 0.198/0.729 s in the small sample. The longest observed main-thread task was 390 → 391 ms. Synchronous per-tab work (five tabs, excluding async WORLD and MUSEUM) was at most 13.8 → 19.3 ms. These observations show a transfer improvement and remaining compression/transaction or scheduling pressure. Earlier concurrent Chromium samples varied widely and are preserved separately. See [raw paired runs](audits/performance-foundation.json). Safari is unmeasured.

## Phase B — earned-run counterfactual
The old match kernel copied the RNG state and constructed another generator on every plate appearance, even when earned-run reconstruction could not make a random draw. The optimized kernel reuses a scratch generator, cloning only for the single/double path. It also removes transient default lists in relief and fielding. The primary RNG draw order is untouched. On the same standard 10-year 7-day replay, profiled match half-innings stayed at 1,516. Random construction fell 6,571→195, getstate 6,406→1,262 and setstate 6,378→1,234. Instrumented wall time was under differing concurrent load. Use counts to attribute the avoided work.

| Checkpoint completed seasons | After Phase A → after Phase B next-season wall s | Context |
| --- | ---: | --- |
| 1 | 10.23 → 11.09 | Two trials each; concurrent load |
| 10 | 21.54 → 14.97 | Two trials each; concurrent load |
| 30 | 20.01 → 13.91 | Two trials each; concurrent load |
| 50 | 18.55 → 15.72 | Two sequential trials per revision after other jobs completed |

The measured 50-year raw checkpoint was 28,478,858 bytes and compressed to 4,935,528 bytes. Peak per-process RSS was 654,360→654,400 KiB, effectively unchanged. From that checkpoint week time changed 3.84→3.53 s and one-day time 4.01→3.54 s. Gzip was about 5.6 s on each version. All four next-year autosave hashes matched, including economy policy 2, roster results, events, notifications and RNG. The 50-year checkpoint was continued from the previous exact 30-year reference before comparing both executables at the same boundary. The 100-year workload remains open.

The next major work should prioritize reducing historical serialization/copying from the ordinary day step and evaluating compression off the main thread with atomic-write and raw-fallback parity. Another target is the remaining per-appearance object/lookup cost. No native-code migration, vectorized RNG consumption or loss of historical records was used. [Raw Phase B data](audits/performance-phase-b.json)

Serial Chromium, two runs per version on the 10-year policy-2 slot at mobile viewport size, gave seven-day totals 5.33→4.71 s and worker action 2.70→2.21 s. Snapshot round trips were 1.61→1.62 s. Read took 0.16→0.21 s and write 0.87→0.67 s in this small sample. Phase B did not change the codec or transaction. Maximum observed long task was 567→418 ms, with synchronous measured tabs at most 14.6→24.6 ms. These timings are observations, not statistical claims about codec or render improvement. Separate heavily contended runs remain in the raw report. iPhone Safari remains unmeasured.

## Update 7 WORLD

WORLDの既存全量経路は互換用に保全。新UIは現在の順位と必要なページだけを取得し、状態が変わればキャッシュを破棄する。標準30年セーブの季中で、従来応答8,327,751 Bから順位1,649 B、名鑑25件2,437 Bへ。Chromiumの3回中央値は旧応答2,703.5 ms、新順位の取得と描画18.4 ms。セーブ保存時間やiPhone Safariの性能を表す値ではない。[条件と生データ](UPDATE7_WORLD.md)
