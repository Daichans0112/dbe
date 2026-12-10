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
