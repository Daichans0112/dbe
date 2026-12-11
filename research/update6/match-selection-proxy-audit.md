# Match-selection proxy audit (P1) — 2026-12-11
Pinned product c6e1547, bundle d68d631a1cabbe9d57fae5a9e689710d0553fad1. Source inspected: match.py, match_model.py, positioning.py, form.py, roster_policy.py, awards.py. This is an analytical extraction of the model-0 sequential PA equations, NOT an executed full match or career. Neutral opponent [50,50,50]; zero fatigue unless stated; zero environmental, defensive and technique modifiers; omit errors, DP, SF, steals and contextual effects. Use awards.py event weights for approximate batting runs per PA; not calibrated WAR. Conditional BB/K/HR/hit and double/triple probabilities follow match.py; all unhit BIP are outs. No random draws. 
## Equal sum profiles (all 180)
|B skill|BB%|K%|HR%|Approx run value/PA|
|---|---:|---:|---:|---:|
|60/60/60|9.04|16.97|3.05|0.01555|
|90/45/45|7.23|14.03|1.71|0.01385|
|45/90/45|7.23|20.68|5.99|0.0302|
|45/45/90|11.56|19.71|1.49|-0.01977|
|100/40/40|6.72|13.77|1.40|0.01005|
|40/100/40|6.72|21.98|6.39|0.02716|
|40/40/100|11.88|20.76|1.19|-0.02994|
|P skill|BB%|K%|HR%|Opponent run value/PA (lower better)|
|---|---:|---:|---:|---:|
|60/60/60|6.84|22.49|1.63|-0.0453|
|90/45/45|8.34|27.68|1.87|-0.03585|
|45/90/45|8.34|17.88|1.30|-0.04914|
|45/45/90|5.45|18.44|2.23|-0.01827|
|100/40/40|8.88|28.18|1.99|-0.02958|
|40/100/40|8.88|16.55|1.28|-0.04629|
|40/40/100|5.32|17.20|2.44|-0.00772|
## Pitching marginal effect: +5 each axis separately, approximate opponent runs prevented per 100 PA
|Fatigue term f|Starting K/suppression/control|K|Suppression|Control|
|---|---|---:|---:|---:|
|0|50/50/50|0.4038|0.68859|0.19277|
|0|75/50/50|0.23196|0.62729|0.20268|
|0|50/75/50|0.34989|0.29102|0.20763|
|0|50/50/75|0.41213|0.7028|0.07255|
|0.25|50/50/50|0.39209|0.72455|0.20063|
|0.25|75/50/50|0.22819|0.66459|0.21111|
|0.25|50/75/50|0.33966|0.30591|0.21757|
|0.25|50/50/75|0.40088|0.74079|0.07575|
|0.5|50/50/50|0.37937|0.76117|0.20808|
|0.5|75/50/50|0.22354|0.70273|0.21913|
|0.5|50/75/50|0.32854|0.32104|0.22736|
|0.5|50/50/75|0.38859|0.77968|0.07883|
## Interpretation and gates
Equal raw sum maps to unequal competition value in this proxy, but no claim yet about actual selection loss. Daily batting assignment and promotion use raw sums; relief deployment uses transformed K+suppression+0.5 control with workload and leverage; closer selection uses transformed sum; starter selection is primarily load/rest within fixed rotation slots. All are different objective functions. Stamina affects BF limits (starter 25+4*(stamina-50)/15 clipped 18–34; ordinary relief 5+2*(stamina-50)/15 clipped 3–12; long relief base 9), not directly PA quality. Therefore compare per-PA quality and total workload separately, not by inventing role multipliers. Next controlled production test: equal-sum specialists matched at same position, fatigue and technique, forced equal exposure for run-value measurement, then normal assignment for opportunity measurement. Candidate selection model should use expected marginal runs plus unchanged position coverage/fatigue constraints, validate against held-out teams before adoption; do not double count stamina or WAR. No changes to product, no L3/L4 claim from analytical proxy. 
