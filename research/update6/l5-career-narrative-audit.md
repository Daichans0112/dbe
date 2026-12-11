# L5 career narrative audit — 2026-12-11
Source: re-downloaded and parsed adaptive run 48723437528 artifacts 16491666420,16490744291,16491766410,16490818844. Engine pinned c6e1547; current dev/v237 now 43c3dc06c70c2992b9c2b7df8de17799be00b541 ("Explain when a selected mentor cannot train"). Do not duplicate Codex mentor/UI integration. Retrospectively selected contrasting cases, not representative prevalence or human playtest.
|Case|Policy|Observed first G by year 2027 onward|WAR by year (missing -> dash)|Career evidence|
|---|---|---|---|---|
|長谷川 智也 516B, 27 at entry|adaptive competition|129/143/134/143/143/143/142/135|2.585/2.588/1.297/4.842/6.662/5.844/3.430/5.564|2027 awakening, 2031 見極め技術, 2034 FA transfer|
|黒瀬 大河 515P, 22 at entry|adaptive stage|0/0/0/0/9/31/8/27|—/—/—/—/.36/.61/1.40/2.21|2029 疾風チェンジアップ, first actual appearance 2031, 2034 salary24m|
|三浦 悠斗 514B, 18 at entry|adaptive competition|0/0/0/0/0/0/0/30|—/—/—/—/—/—/—/1.194|2027 awakening, 2029 release/transfer/sign, 2034 first actual game|
|山口 颯太 516P, 18 at entry|balanced|0/0/0/0|—/—/—/—|farm G24/24/0/28, release/no_offer_retire 2030; all six branches retired after four years|
## Design implications
- Different narrative horizon by career stage: immediate selection/first appearance; first useful skill or technique; regular role, records; contract and legacy. Goals should be evidence-backed, optional, attainable but not guaranteed, disappear/advance after actual event. No fabricated story or forced win.
- Roster status first is not actual first appearance (515P 2027 and 514B 2029). Use record G rather than status for milestone. Preserve ambiguity of promotion score; not exact probability.
- Long farm spans can be engaging if meaningful changes are visible; show observed skill delta and contribution of training separately, comparison to competition, actual farm workload, technique, contract risk where known. Do not hide natural progress or guarantee future employment. If stable no need to force monthly decision; allow advance to genuine changes, mandatory decisions remain blocking.
- Failed career: honest ending with actual innings/appearances, gains, choices, biggest obstacles from evidence, no invented success. New career option and seed preservation. No forced resurrection; independent league/other pathways deferred unless already product scope.
- Candidate narrative summary uses actual event and record ledger; avoid causal claim 'training caused promotion' absent counterfactual. Distinguish same-year vs actual event date, earned salary vs next contract, missing WAR vs zero.
- Potential issue for Codex review already in integration gate: 514B receives contract/salary despite zero first appearances through 2033. Not established defect; inspect market context. No extra code tuning requested now.
## Next independent experiment
Create read-only career story extractor with deterministic milestone rules and fixture tests, then validate against actual artifacts. No HOME modifications or new notifications implementation until owner playtest. Existing L5 protocol controls human evidence. No product changes or device test here.
