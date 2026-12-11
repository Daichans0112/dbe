# Update 5 — player agency and attachment
User iPhone Safari feedback 2026-12-10, screenshots 12:03 and 12:06. Old training copy and museum 95 entries differ from tested r9 source (archive returns focus only); deployed version/cache not verified. Do not dismiss feedback as stale. No LAB publication without approval.

| ID | Priority | Acceptance |
|---|---|---|
| U1 | P0 | Verify actual deployed asset/version, expose build ID, test upgrade from r8 cache without losing saves. |
| U2 | P0 | Museum only user-played careers, current focus included when evidence exists; NPC records in WORLD. Never silently lose previous user careers; design persistent ownership before cross-career storage. |
| U3 | P1 | Training cards grouped by purpose, compact mobile layout, selected plan, actual affected stats, fatigue and limitations; no fabricated probabilities or partners. Solo training explicitly labeled; mentor separately. |
| U4 | P1 | Mentor cards show name, actual relevant skill gap, teaching suitability, teachable technologies, weekly cadence and uncertain outcomes; distinguish no eligible tech from no skill gain. |
| U5 | P1 | HOME supports offseason choices and next-year progression; EVENTS remains meaningful in-season with pending choices and dated committed history. |
| U6 | P1 | Routine milestone and training/mentor outcome feedback from committed events; distinguish ordinary, great, rare; batch fast-forward, no popup spam, preserve acknowledgement/replay. |
| U7 | P1 | Mobile bottom nav native horizontal swipe, selected tab visible, no reset on render, Safari manual verification. |

Then titles, career narrative, owned museum collection, share cards, goals and skip-to-event as proposed; validate actual evidence and avoid fabricated histories. U1–U7 precede cosmetic polish. Test both roles, old saves, mobile browser and final independent audit.

## Page agency and feedback
- HOME progression and offseason decisions; PLAYER research and goals; RECORDS comparison and goal tracking; WORLD search and watchlist; MUSEUM owned career collection, display editing, comparison and sharing; EVENTS choices and history; SYSTEM settings and backups. Proposed, not all implemented.
- Mentor teaching and largest skill gap displayed; detailed comparison collapsed. Museum UI filters to current focus as defense in depth; persistent cross-career collection still open.
- Progress feedback 2e685e0 and celebration 8db894c: committed before/after net skill gains, league changes and positive mentor outcomes; modal only for great mentor or farm-to-first when no other dialog is open. No new RNG. Transient feedback, not a durable notification queue. Test simultaneous notices, bulk progression and modal dismissal before release.
- 48464231650 passed; 48464231659 was in progress when checked. Latest celebration CI pending. No LAB deployment.

## Career entry redesign (user direction)
- Normal mode: hide manual seed input; generate world seed internally. Proposed draft: three eligible candidates per round, two redraws, choose one from current round; persist pending draft and redraw count across reload. New careers remain unrestricted. Reveal age, route, current strengths and imperfect scouting hints, not exact latent potential or awakening eligibility. No forced favorable RNG or guaranteed rainbow. Confirm before replacing autosave; preserve manual slots and exhibits. Candidate preview must not mutate active career.
- Future sandbox / laboratory mode: custom player creation (age, role, skills, talent, traits, growth curve, learning/adaptation/innovation, health and optional awakening/legendary demonstration). Separate provenance and museum filter; no normal-mode rarity/record claims or achievement equivalence. Distinguish naturally simulated outcomes from forced demonstrations. Keep manual seed in advanced reproducibility/debug tools only. Do not implement full sandbox in update 5 without scope review.
- Current new-career dialog still exposes seed; replace before release. Draft UI and persistence are not yet implemented. Verify identity persistence, cancellation, reload, selection, backup and cross-career collection.

## Monetization decisions
- GOD MODE (formerly laboratory): paid, confirmed by product owner. Free normal simulation remains intact.
- Unlimited draft redraws and additional museum display slots: paid candidates; pricing and entitlement design pending.
- Stamina monetization: optional idea, deferred because progression restrictions may undermine long-career enjoyment. No stamina restriction in current scope.
- Draft engine 1a8311a passed CI 48466534450 and 48466534422. UI 1c85341 uses sessionStorage for same-tab draft continuity; verify role switching, cancellation, successful commit, first launch, existing-career role choice and reload. Existing browser WT may need migration from direct start to draft selection. No paid enforcement or LAB release yet.

## Dedicated visual production phase
Product owner requests high-quality player portraits, event popup imagery and overall visual polish. Plan reusable original/generated assets, consistent player appearance across career, team colors, rarity-specific effects, museum cards and trophies. Prefer bundled assets or deterministic compositing to avoid per-play generation cost. Verify mobile memory, licensing, accessibility and asset size. Separate from current gameplay implementation; no visual assets approved yet.

## International career expansion — elevated product priority
User highlights overseas ambition as a core motivation for continued play. Prioritize MLB as first international destination; support NPB posting/overseas FA, independent league to NPB, direct overseas entry including independent-to-US minor/MLB pathways, return to Japan. Design league-specific competition, scouting, translation of performance, contract/eligibility and promotion/relegation without guaranteed success. Separate full multi-league simulation from lightweight initial implementation; no automatic claim that current MVP includes it. Evaluate timing before commercial release; exact release scope and phase not yet approved. Preserve career identity, historical records, museum provenance and NPC/player parity across leagues.

## Career reflection and collection comparison
- Implemented: annual timeline merges recorded results, career events, achievement and technology evidence by year. Museum saved exhibits filter by role and favorite; two exhibits can be compared with first-team and farm totals shown independently, including missing records. Filters leave comparison selections intact, with an explicit clear action.
- Implemented: advancement shows committed practice-day counts by plan. Displayed net ability changes can also include non-practice effects. No change to growth, draft, or awakening probabilities.
- Next: browser playthrough through weak-player development, setback, recovery and retirement, including whether the record gives a reason to replay. Evaluate contextual choices when training stagnates and reveal distinct career honors at the right time. Expand timeline to season summaries with specific causes where evidence exists. Sharing, portrait art, and international career routes remain separate.

## r10-rc1 release review
- Implemented and measured: first appearance and career-count milestones, committed research and game/appearance feedback, real promotions and demotions in the timeline and exhibit, and retirement summary with archive navigation. Existing saves keep their prior evidence and roster policy.
- Open release checks: representative human play of a weak batter and a typical pitcher, iPhone Safari upgrade and restarts, explicit LAB approval. The automated long-career evidence and release test commands are in DEVELOPMENT_HANDOFF.md. International routes and Update 6 remain outside the candidate.

## Release boundary during Update 6
Keep release/r10-rc1 fixed at c9ea967. The development branch now adds the versioned domestic market while the Update 5 human play and iPhone Safari gates remain open. Use UPDATE6_SPEC.md for the market backlog. No implicit LAB approval.

Update 6 B adds staged contract choices on dev/v237. Release/r10-rc1 and its human enjoyment and iPhone Safari gates remain separate. Update 6 C owns multi-seed and long-horizon market calibration per UPDATE6_SPEC.md.
