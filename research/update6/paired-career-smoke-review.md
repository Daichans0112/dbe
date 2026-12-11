# Paired career smoke and integration review — 2026-12-11
Product commit c6e15475f06b5f65204da021aad1e6b7dd3152a4, bundle d68d631a1cabbe9d57fae5a9e689710d0553fad1. Research commit 20fd925. CI run 48720402085 succeeded; artifact 16489976904 downloaded and parsed locally. 16 completed careers, 48 player-seasons, 2 clubs, 36/30 games, foundation 1, match 0, economy 2. Four policies branched from a copied initial checkpoint per seed/role. Decline optional events; auto market. Same initial RNG, not identical subsequent RNG. Mentoring selects a candidate each season; no offseason focus. No errors reported.
|Seed/role|Plan|Final core axis 0|First/farm G total|WAR sum (missing as zero only for display)|Cash salary+guarantee, million yen|Awakening events|
|---|---|---:|---|---:|---:|---:|
|42 B|balanced|52.175|0/66|0|15|0|
|42 B|contact|58.548|0/70|0|15|1|
|42 B|analysis|58.374|0/78|0|15|1|
|42 B|mentor|58.374|0/74|0|15|1|
|42 P|balanced|54.947|2/16|.331|15|1|
|42 P|strikeout|55.522|2/16|.328|15|1|
|42 P|analysis|54.947|2/16|.331|15|1|
|42 P|mentor|54.947|2/16|.332|15|1|
|101 B|balanced|51.554|0/12|0|15|0|
|101 B|contact|57.910|0/36|0|15|1|
|101 B|analysis|57.586|0/36|0|15|1|
|101 B|mentor|51.857|0/13|0|15|0|
|101 P|balanced|37.910|1/17|.261|16|0|
|101 P|strikeout|37.915|1/17|.261|16|0|
|101 P|analysis|37.910|1/17|.261|16|0|
|101 P|mentor|39.447|5/14|.546|16|0|
All plans have the same final league within each pair group; both pitcher groups end first, both batter groups farm. No salary separation. Seed101 B focus/analysis gain in appearances is associated with awakening, not proof of direct focus effect. Seed101 P mentor changes usage and WAR without a recorded awakening. Verify through wider cohort; do not claim dominance, causal decomposition or L4. Actual practice sessions recorded: nonbalanced daily 28–36 per season, mentor 5–6. Balanced is natural growth not zero development. Missing first-team WAR should remain null in raw output. No evidence of L5.
## Reconciliation
Codex already implements tests/training_returns_audit.py (509/510, 2 clubs 72/60, 5 years, B, balanced/contact/analysis) and simulation_lab.py advance_season. Overlap identified: batter focus/analysis comparisons and action-loop orchestration. Do not maintain separate equivalent product tests or ask Codex to rebuild them. Independent runner adds exact initial checkpoint branching, mentor, pitchers, WAR/cash/moves/events, and pinned provenance. Existing smoke remains reproducible; next expansion should reuse simulation_lab.advance_season where compatible, and extend existing audit rather than duplicating its scope. Check decision policy and mentor calendar against Bridge, record actual rather than configured exposure. Research role is evidence and candidate analysis only.
Foundation audit explicitly requests natural training comparisons; HOME responsive pass specifies mutually exclusive preparation, no time advancement on selection, rest pauses mentor. Existing bridge routes used without altering those semantics. Model G remains opt-in, existing saves unchanged. Economy 2 is current bridge default; Policy 3 research must be labeled separately. No product changes, release, or main merge. Codex uncommitted changes and all prior prompts not independently observable. No new progress percentage.
Next: use existing harness, standard 12-club cohorts, pitcher role and age/trait strata; compare direct gains and awakening-mediated outcomes separately; include injured/unavailable, mentor loss, unsigned and retired; assess first-team opportunities and salary beyond three years. Keep raw result artifact and this durable summary.
