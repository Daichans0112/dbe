# DBE project handover — 2026-12-09
Status: recovered working baseline, not a complete transcript or exhaustive approved specification.
Read DEVELOPMENT.md, AGENT_WORKFLOW.md, COMPETITIVE_DESIGN.md and PERFORMANCE.md alongside this document. Code and exact-revision CI are authoritative for implementation status.

## Product direction
Initial product: free iPhone/PWA CAREER MVP, living baseball world in which a player lives a career. Shared simulation for protagonist and NPCs. OBSERVER and SUPERVISOR are observation/intervention capabilities rather than independent MVP modes. GM/manager and paid GOD MODE are future candidates. Differentiation is autonomous changing baseball world and environment-dependent careers, not number of modes.
C01–C06 are core CAREER MVP work; C01/C02 were active priorities. Exact definitions and acceptance criteria not recovered; do not invent them. C07–C12 recovered themes: presentation, achievements/hall of fame, salary/assets, relationships, additional scenarios, monetization. Some supporting features already exist; these themes are not blanket release gates.

## Persistent recovered backlog (not exhaustive)
- Realistic matchup and league distributions; era/ball/stadium effects; extreme-stat frequency, pitcher/batter balance, retirement and awards calibration.
- Individual fielding opportunities, expected outs, actual outs, errors; DP/SF/throwing attribution; empirical defensive WAR and positional adjustment.
- Career variety, latent traits, independent catching, injury/fatigue, mentoring, meaningful training decisions.
- Actual-record-based achievements, retrospective compound titles and nicknames, world-relative rarity, museum and unusual/unsuccessful careers.
- Transfers, FA, trades, salary, overseas and independent leagues, economy and career investments.
- Endogenous original pitches, batting and fielding techniques, invention, adoption and lineage; see COMPETITIVE_DESIGN.md. No mandatory cross-run power inflation.
- Long-running world (330-year aspiration), configurable environments and sandbox separation, stable identities and provenance.
- Performance, save compatibility, Japanese labels, ability/rarity colors, UI, archive, optional paid extra favorite slots; commercial feasibility and AI costs.
Preserve deferred items; do not silently delete or treat proposals as approved defaults.

## Verified development checkpoint
Development branch dev/v237, draft PR; production main requires explicit approval. LAB repository Daichans0112/dbe-lab is a preview, not source of truth.
Runtime checkpoint 88b4c28: individual fielding FCH/FXO (millionths)/FO/FE.
CI success confirmed for 40d41d8 (unit regression), dac003d (full season reconciliation), 62b4892 (first/farm annual player ledger reconciliation).
Existing WAR still uses proxy field_runs. DP currently counts one primary fielding success, not two attributed outs. Difficulty and allocation provisional. LAB not updated to this checkpoint.
Historical conversation reports 20 worlds / 1200 MVP awards, WAR leader won 837 (~70%); candidate pool top 12 WAR. Not rerun here; exceptional historical-record candidacy was a proposal.

## Next milestone
Complete individual fielding model: review DP/SF/throwing attribution, calibrate league outcomes and compare with baseline, migrate defensive WAR with conservation and old-save compatibility tests. Review scope against CAREER user value; avoid unbounded fidelity work. Then exact-revision CI and LAB preview under existing release rules.

## Working protocol
Batch implementation, review, tests and fixes into meaningful feature milestones. Routine development and tested LAB preview need no separate specification approval; production merge requires explicit approval. Report actual changes and verified results, blockers and unresolved decisions. Distinguish user decision, continuation signal, and no action. No claim of background work without a running job.
Update this handover at milestone boundaries. Original conversation reached length limit; full transcript and complete backlog were not recoverable. Ask only when missing information materially affects a decision. Do not represent this document as complete recovery.
