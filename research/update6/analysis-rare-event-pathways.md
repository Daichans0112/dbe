# Analysis and rare-event pathways — 2026-12-11
Pinned bundle d68d631a1cabbe9d57fae5a9e689710d0553fad1. Inspect latent.py, training.py, awakening.py, awakening_policy.py, checkpoint.py, technology.py, traits.py. Analytical full-availability upper-envelope, not career incidence.
Daily latent growth x'=x+(100-x)*.025/143; full 143 days per season. Years to thresholds:
|Initial|60|65|75|
|---:|---:|---:|---:|
|35|19.42|24.76|38.22|
|45|12.74|18.08|31.54|
|50|8.93|14.27|27.73|
|55|4.71|10.06|23.51|
|60|0|5.34|18.8|
|65|0|0|13.46|
|75|0|0|0|
Analysis increases learning and innovation, not adaptation. Insight requires age>=20 and learning/innovation>=60; genius awakening requires normal potential, age<=peak, learning>=65, max talent>=70. Past-life requires adaptation>=60 and learning>=55; second origin adaptation>=65, age>peak+2 and max skill>=55. Legendary research requires innovation>=75 and adaptation>=60 plus technique-specific core/physical thresholds; conditional weekly legendary draw .008. Analysis alone cannot satisfy all these gates. One secret awakening per career; conditional selection uses special pool with .35 probability when both basic and special eligible. Modern awakening policy 2 (new CURRENT checkpoint) raises annual eligible draw from .10 to at most .20, with up to .05 practice and .05 miss credit; analysis not unique in practice credit. Mentor weekly rather than daily credits. Do not claim analysis multiplies all rare events or annual direct growth. Ordinary technology chance scales squared innovation and has availability and slot constraints. Selection of special awakening can compete with basic awakening; early basic awakening closes later opportunities. Existing career_exposure_audit.py already studies rarity and retirement; extend/reuse rather than duplicate. Need report competing retirement and first-awakening outcomes by policy. No tuning, release, or L4 certification. Adaptive CI 48723437528 still running at review start.
