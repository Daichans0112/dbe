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
