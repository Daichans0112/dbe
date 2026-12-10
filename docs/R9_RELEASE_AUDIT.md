# R9 independent release audit
Status: OPEN. No LAB deployment or main merge until review and explicit approval.

## Gates
- A: browser walkthrough for B/P, fresh start, training/rest/mentor, choices, season rollover, save/reload, retirement/museum. Record reachable paths and distinguish fixtures from natural encounters.
- B: cross-feature invariants: injury/rest prevents practice, awakening eligibility/misses, mentor/research interactions, notice acknowledgement, historical evidence consistency.
- C: stress: repeated advances and split/reload, multiple slots, malformed import, long save artifact reuse, extreme fatigue and roster constraints. Do not regenerate 50 years without cause.
- D: independent review of engine and UI, policy defaults, save migration, RNG, pending choices, statistics and display. Record severity, reproduction, disposition and regression.
- E: game experience: meaningful choices, discoverability, mobile layout, pacing; distinguish reviewer judgment from actual playtest.
- F: release manifest, version, asset consistency, rollback, final Quick/Full and explicit approval.

## Initial static findings (not yet reproduced)
- P1: mentor sessions use a separate practice path and do not increment C practice days. Decide equivalent effort credit without double counting.
- P2: daily training may return True when physical/skill gain is zero; determine whether effort alone is intended to qualify.
- P1: career.simulate uses default integrated.run awakening_policy=1 while new current-RNG checkpoints opt into 2. Explicitly align or label audit policy; preserve legacy reproduction.
- P2: standard 50-year browser artifact predates policy 2; verify policy counters persist in modern browser save/reload without repeating long simulation.

## Existing evidence
Final Quick/Full 48443686931 passed; standard 50-year Python 48441034312 and Chromium 48443255769 passed. These are inputs, not substitutes for this audit. iPhone hardware remains untested.

## Review round 4
- P1 mentor credit and direct simulate policy fixed in 38374f4; Quick/Full 48444855813 passed. Effort rather than positive gain qualifies for C by design (P2 closed).
- 18 paired short seasons (42/509/3201 x B/P x 3) passed exact bulk/mixed JSON replay and roster/ID/awakening bounds. Not a standard league incidence audit.
- Mobile Chromium WT 48445031877 running. Fresh B/P, seven tabs, training, advance and persisted policy/reload.
- Release asset review: sw.js lists index, persistence, worker, engine bundle, manifest and service worker; worker fetches the same bundle and pinned Pyodide 0.27.7. Cache key dbe-237-r9 is already present on dev; must change to a fresh candidate key if any earlier r9 assets were served under it. Verify actual LAB cache key before deployment; no deployment performed. Manifest start_url relative to scope.
- UX hypotheses (P2): training choice guidance, qualitative awakening effort explanation, retirement navigation and revival discoverability. Avoid exposing exact hidden odds; defer nonblocking redesign.

## Final independent WT evidence
- 48444855813 Quick/Full passed, 18 paired short seasons exact. Mentor credit and direct simulation policy aligned (38374f4).
- Browser WT 48445031877 initially failed because mandatory recruitment notice intercepted navigation; test corrected (656b77c). 48445429531 passed B/P at 390x844, all seven tabs, analysis training, seven-day advance, policy-2 save and exact reload. No page errors. Not full retirement or Safari coverage.
- UI guidance improved 582aed1; browser workflow now triggers on all six release asset changes (f802037). Final exact-candidate CI pending.
- LAB main sw.js verified r8 cache; dev r9 distinct. Before publication verify six assets and source commit, preserve LAB rollback revision 55dbbaeb4c0597c1267681ddfe33a615458e5585. Explicit approval required. Actual iPhone smoke remains open; exposure targets remain unproven, bounded C+D is provisional per user direction. No deployment.
