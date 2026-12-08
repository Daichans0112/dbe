# Competitive design inputs — 2026-12-08

Evidence: user-provided screenshots of two baseball games; internal mechanics and market uniqueness not verified.

## Baseline expectations
- Career: weekly decisions with visible tradeoffs, milestone celebrations, skip to next meaningful event, rival/role context, career earnings and training investments, achievements with progress, persistent archive and backup.
- Simulation: custom talent archetypes and potential, weighted generation by age/role/position/two-way, historical and variable run environments, cumulative fatigue settings, optional extreme-stat sandbox, achievements for unusual and unsuccessful careers.

## DBE design decisions
- One shared world engine; protagonist and NPCs obey common rules. No duplicated simulation for modes.
- Separate fixed achievements, compound titles, empirical world-relative rarity and evidence-backed career narratives. Rarity is not strength. Do not award permanent talent inflation for previous careers.
- Preserve player IDs, event provenance and world/configuration identity in records. Sandbox records must not contaminate standard-world rankings.
- REALISTIC, SANDBOX and WHAT IF are configuration profiles, not independent engines. Historical environment calibration requires data; do not claim realism before validation.
- Career interventions must affect actual simulation, with costs, uncertainty and opportunity tradeoffs; optional automation and stop-at-milestone.
- Future economy: contracts, earnings, training/care investment and recurring costs; avoid unconditional stacking and pay-to-win.

## Prioritization
1. Existing core engine, save compatibility, performance and meaningful career intervention remain the active priorities.
2. Capture milestone/event evidence and career history through shared schemas as relevant features are implemented.
3. Add archive/achievement progress and world-relative rarity once supporting records exist.
4. Add configurable generation and environment profiles, economy, richer presentation and cross-career world continuation in later milestones.

No new release gate or immediate scope expansion. These findings supplement the existing backlog; validate dependencies and reuse existing implementations before adding features.


## Okazu Koshien reference (user screenshots and firsthand play account)
Observed: compact color-coded roster ratings, training cards with multiple visible/latent effects, bulk limit-break UI, scouting pool and tiers, narrative choices. User reports fixed character initial talents, progression beyond 100, retained stronger characters across runs, expanding scout pool, real-player-inspired food characters and endgame bosses. These mechanics are reported by the user, not independently verified.
DBE direction: discovery -> development -> career outcomes -> archive -> new challenges. Preserve realistic baseline without compulsory cross-run stat inflation. Consider optional legacy-world mode importing retired career legends or descendants, separate from neutral simulation; sandbox limits and records separate. Unlock archetypes, scenarios and scouting knowledge, not mandatory power bonuses. Rare negative traits and unusual careers also collectible. Hidden achievements revealed from actual records, not arbitrary labels. Training methods should affect multiple linked attributes and latent learning/adaptation with tradeoffs; distinguish innate talent from trainable skills. Endgame challenges can use historically calibrated elite teams or career objectives, not mandatory inflated opponents.
Immediate feedback backlog: Japanese trait/event labels, ability and rarity colors, variable entry ages and routes, speed/fielding/catching training, latent attributes with causal effects, secret achievements. Catching must have an actual game effect before exposing an independent rating. No new release gates; implement core mechanics before collection UI. Cross-run inheritance remains an optional design proposal, not an approved default.
