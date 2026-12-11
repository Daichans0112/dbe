# Awakening capacity candidate — 2026-12-11
Owner proposal: hidden awakening capacity may vary by player; natural genius and second-bloom types could have at least one guaranteed awakening, with second-bloom awakening no earlier than its later bloom. Other conditional guarantees possible. Research candidate, not approved product tuning.
## Current semantics
awakening.py exits on any secret_awakenings entry. Natural genius is a potential trait at draft; genius_awakening is a transition from normal to genius, not the same thing. traits.legacy second_peak is a retrospective label from observed decline and recovery, not a birth trait. SECOND_ORIGIN is an awakening that changes peak age, not evidence of a realized second peak. Do not use retrospective label as a prerequisite for its own cause. career_rarity.py deduplicates awakening outcomes by subtype, so count and timing need separate metrics. Existing rarity_audit.py uses audit_lock to disable awakening, preserve in tests. Existing career_exposure_audit.py handles retirement as competing risk.
## Candidate structure
Versioned opt-in awakening policy; persist hidden capacity drawn on stable world/player stream, distinct from guaranteed entitlement, realized count and per-event eligibility. Preserve old saves and policy2 default. Test ordinary capacity 1 with rare capacity 2/3, possibly zero only if empirically justified; no numerical distribution adopted. Natural genius entitlement at least one eligible awakening before a defined deadline, not necessarily genius_awakening; do not let acquired genius trigger recursive entitlement. Prospective second-bloom potential, if introduced, separate from retrospective second_peak label; unlock entitlement only at a late eligible phase, not by forcing a realized career recovery. Alternative use SECOND_ORIGIN eligibility as late entitlement with no new birth trait. Guarantee conditional on remaining active and eligible; unconditional before-retirement guarantee would require explicit retirement override or early forced event, neither approved. No duplicate exclusive traits; cap repeat ordinary axis breakthroughs or require cooldown, reset misses after success, unique RNG key per committed opportunity, no additional draws from reload. Ensure multiple awakenings do not erase exceptional ratings.
## Illustrative fixed hazard calculation
For n eligible independent annual draws of fixed p, probabilities before applying cap or retirement:
|p|years|zero|exactly one|at least two|
|---:|---:|---:|---:|---:|
|0.1|5|0.5905|0.3281|0.0815|
|0.1|10|0.3487|0.3874|0.2639|
|0.1|20|0.1216|0.2702|0.6083|
|0.15|5|0.4437|0.3915|0.1648|
|0.15|10|0.1969|0.3474|0.4557|
|0.15|20|0.0388|0.1368|0.8244|
|0.2|5|0.3277|0.4096|0.2627|
|0.2|10|0.1074|0.2684|0.6242|
|0.2|20|0.0115|0.0576|0.9308|
Not actual policy2: it has practice/miss-dependent chance and eligibility, retirement, one-cap. This shows why simply removing cap may make multi-awakening ordinary. Validate capacity distribution, guarantee timing and realized rarity independently. Compare matched natural cohorts by entry potential and timing, count 0/1/2/3+, subtype, age, pre/post peak, retirement before entitlement, upper-tail career WAR and historical rarity. Include synthetic conditional fixtures and natural held-out careers, no forced successful career as population evidence. Keep analysis opportunity cost and multiple viable strategies. No product code, no default change. Adaptive L4 run 48723437528 still in progress with three artifacts at audit time.
