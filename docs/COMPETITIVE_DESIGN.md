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


## Endogenous baseball technology
User confirms family trees already exist in Baseball Life; genealogy alone is not differentiation. Prioritize techniques as persistent world entities: original pitches, batting mechanics and fielding techniques, inventor ID, discovery year, prerequisites, effects, costs, adoption and lineage. Joint training with actual players or coaches: separate opportunity and outcome draws, failure/success/great success, learner and mentor compatibility, diminishing returns, deterministic independent RNG and checkpoint persistence. Techniques must affect actual matchup/fielding outcomes, not cosmetic bonuses. Opponent adaptation and counter-techniques are future research; no guaranteed innovation or infinite stacking. Apply to NPCs as well as protagonist. Patentability and freedom to operate are unverified; preserve dated design records and seek professional review before public disclosure of potentially patentable details. This is a design direction, not an implemented feature.

## Discovery and sharing (2026-12-09)
Maintain current invention frequency provisionally; audit by talent cohort. Expand procedural names, retain unique technique IDs even when names coincide. Benchmark 1in8b.life independently; no source copying or claims of completed source analysis. UI phase: shareable cards for rare recruits, techniques, achievements and unusual careers; rarity based on meaningful predeclared predicates and calibrated generation statistics, not arbitrary products of exact attribute probabilities. Distinguish annual event rate from career probability. Include weak but unusual players. Retain technique lineage and retired inventor records; revival and world-wide adoption remain backlog.

## LAB r8 user playtest (2026-12-09)
P0 mobile bottom navigation: horizontally scrollable, all tabs reachable; verify Safari. P1 museum defaults to protagonist and previously user-played careers, NPC awards remain in optional world records, not collection. P1 events: meaningful in-season and offseason turning points, choices with tradeoffs and consequences, avoid repetitive annual training-only choices; audit actual triggers and frequency. P1 technique agency: show available training partners and their known teachable techniques before choosing; explicit joint training for protagonist transmission, no silent NPC passive transmission to protagonist; preserve autonomous invention with discovery notification. Show acquisition popup/event, teacher name, cause, date, effects and history; batch discoveries during fast-forward. Audit screenshot date mismatch (2028 home vs 2029 event and 2030 technology), initial veteran late-bloomer awards without prehistory, and implausible cross-domain technique effects. Preserve NPC world simulation and historical records. These are pending except navigation CSS fix; do not mark verified until tested.

## Secret turning points (user direction 2026-12-09)
Ordinary success and great success must not trivialize growth; provisional positive caps 2 and 4 on 0–100 stats, separate durability scale. Rainbow SECRET outcomes are exceptionally rare, conditional on player history and aptitude, not a purchasable or repeatable reroll. Candidates: latent talent ceiling breakthrough, earned genius/iron-body trait transition (preserve origin/history), personal signature pitch/form/fielding or two-way technique with actual engine effects and very low transferability, rare exclusive ability, +6–7 single-stat breakthrough. Distinguish innate traits from acquired equivalents; no cosmetic-only abilities or fabricated real-player names. Calibrate per-career incidence before release; no stacking or unconditional power. Persist provenance and shareable rarity. Rainbow UI and secret mechanics pending. Expand contextual/chain events: overlooked talent, surpass mentor, adaptation to aging, last cohort member, opponent-inspired technique, farm veteran mentor. Outcome popup must reflect committed actual effects, never preview RNG. Startup latency remains priority.

### Eligibility and cross-feature discovery review
Legendary outcomes must use player-specific eligibility before RNG: role, physical and latent aptitude, current play style, training intent, actual career history and technique lineage. NPC intent should be inferred from recorded development behavior; do not assume undocumented preferences. Eligibility can evolve after injury, aging or style transition. No universal legendary loot pool. Preserve ordinary technique rate and separately calibrate secret incidence. Review reusable reveal presentation across recruitment, latent discovery, technique invention/learning, turning points, milestones, rare career titles and retirement museum; rainbow reserved for verified extraordinary rarity, not merely high WAR or routine awards. Use committed event IDs, batch fast-forward reveals, optional skip/reduced motion, no extra simulation or heavy startup assets. Review rare negative/sidegrade traits and unique weak-player careers as well as power. All pending implementation. Batch related engine/UI/test commits where possible to avoid intermediate CI failure notifications.


## Rainbow encounter and acquisition positioning
- Target protagonist cumulative exposure, not NPC population: provisional 60–75% at 10 played seasons and 85–95% at 20, across all meaningful rainbow outcomes. Measure actual careers including early retirement and eligibility; no guaranteed pity or universal loot pool. Individual named awakenings may be far rarer. Do not interpret conditional event probability as annual incidence.
- Preserve existing gold trait value; compare career outcomes and effect magnitude within comparable domains. Rainbow should unlock distinctive possibilities, not unconditional dominance. Audit rarity labels against existing UI.
- Store listing/onboarding: show an illustrative rainbow awakening and legendary technique discovery as a hook, alongside ordinary career gameplay. Never imply guaranteed acquisition; use actual captured UI before release. Preserve surprise by revealing only a few examples, not the full catalog. SNS sharing should expose provenance and actual outcomes, not fabricated rarity.
- Before LAB publication: measure protagonist exposure by career length, archetype, training and role; calibrate aggregate opportunities while preserving eligibility, test effect strength and acquisition provenance. Current probabilities are uncalibrated.

## Permanent design principle
「現実を起点とし、現実を超えるドラマを生み出す」。全機能で一次資料の制度・統計・事例を調べ、制度の目的と機能を理解してから、DBEが再現する部分と簡略化する部分を記録する。根拠のある暫定値を使い、内部整合性、現実との比較、操作性と長期の面白さを分けて検証する。第7弾以降にも適用する。
