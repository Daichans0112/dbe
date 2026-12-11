# DBE agent instructions
Read docs/DEVELOPMENT_HANDOFF.md, docs/COMPETITIVE_DESIGN.md and docs/PERFORMANCE.md before changes. Latest explicit user decisions override older docs. Work from dev/v237; use isolated task branches/PRs if required by Codex. Never merge main or publish dbe-lab without explicit approval.
Autonomously select P0 then P1 tasks, group 3–5 related changes, implement, test, review, fix and retest. While CI runs, work on independent tasks without conflicting edits. Aim for roughly 60 minutes when requested, not a guaranteed duration. Do not stop merely to report a plan. Do not fabricate test results or claim background work. Record actual commits, CI links, metrics, remaining risks and decisions. Update handoff/backlog after each batch. Preserve save compatibility, deterministic RNG, shared NPC/player rules and historical provenance. Do not silently remove features or loosen tests to pass.
Engine source of truth is engine_bundle.json (filename -> Python source); extract for local tests, write changes back into bundle. index.html is UI. Read .github/workflows/career-check.yml for current test commands; install numpy scipy and use Node for JS checks. Do not commit generated extraction files unless repository conventions require it. Verify exact branch and current HEAD. Run quick regressions and full integration; distinguish device tests from syntax checks.
Report in Japanese; action status: 要判断 / 要承認 / 要継続 / 要再開 / 対応不要. Ask only for material decisions. No release before integrated gates in handoff.

## Gameplay experience review (permanent)
For each development batch and release review, independently evaluate anticipation, meaningful agency, attachment even to weak players, emergent surprise, and replay motivation. Technical CI success is not evidence of fun. Distinguish actual playtest observations from design hypotheses. Prioritize fixing repetitive or meaningless interactions over adding feature count. Include mobile walkthroughs and representative ordinary careers, not just rare success cases. Record findings and next actions in handoff/backlog.

## Performance verification
Use L1 production-function probes, L2 integration, L3 headless world replay and L4 full browser tests as described in docs/PERFORMANCE_LAB.md. L1–L3 skip view rendering, transport serialization, unrelated modules and per-action persistence unless those boundaries are under test. Measure comparable checkpoints and repeat timings. Preserve game decisions, RNG, durable saves and recorded evidence, then verify exact replay before calling an optimization safe. Keep desktop Python, Chromium and iPhone Safari measurements separate.

## Product design evidence
「現実を起点とし、現実を超えるドラマを生み出す」。第7弾以降を含む全機能で、制度・統計・事例の一次資料を確認し、制度の目的、再現範囲、簡略化の理由、係数の根拠を記録する。内部整合性と実データとの外部妥当性を分けて確かめ、最後に遊び心地を評価する。単一seedへの適合や根拠のない上限で分布を強制しない。

For every design review record five separate findings: external validity, internal consistency, distribution (including tails), play experience and falsifiability. Use fixed fixtures to isolate causality and natural worlds to challenge population claims. Historical CI results do not substitute for a fresh baseline or human play evidence.

## Product and model integration
ChatGPT owns research and calibration of match conversion, ratings, development, WAR and salary models. Codex owns product flows, lifecycle and persistence, UI, performance and integration. Preserve versioned candidates and their evidence. Keep forecasts/quote terms separate from club budgets, rights, negotiation and settlement so externally calibrated models can be integrated without changing saved career decisions.
