# Update 6 role WAR and salary candidates

User narrowed this batch to P0-1 with 11% remaining. Baseline 3e299ee. This is a save-versioned experiment for new economy-3 careers started through the Lab or explicit engine payload. The shipped browser default and prior saves keep policy 0. The model and coefficient split allows counterfactual tests without retroactively recalculating stored annual records.

- **0**: existing shared pitching run baseline and policy-3 pricing.
- **1**: estimate runs allowed per out separately for majority starts and relief. Shrink each role toward the overall rate with one club-season of prior outs. Missing starts use the shared baseline. Actual outs still weight the replacement allowance. The legacy 57/43 batting/pitching replacement budget, 10 runs/win and club defense-transfer accounting stay in place for isolation. This tests observed role context, not a claim that the starter/reliever replacement levels are known.
- **2**: candidate 1 plus a club's first-team quote component for expected availability, referencing the ¥5m game floor and ¥16m NPB registration-pay reference. This is base quote pricing, not actual daily supplemental cash. The provisional competitive premium is `20v+9v^1.45` million for positive delivered expected WAR. It maintains an uncapped premium, is independent of statutory renewal constraints, and is intended to test sensitivity. The coefficients are exploratory; they were not fitted to a matched player-contract dataset. Health independently affects the base availability component and the projected contribution it is paid for; it is not reapplied to delivered WAR. Contract rights, fiscal limits, vacancy competition, preference, clearing and terms remain governed by their existing constraints. See [NPB evidence](NPB_ECONOMY_EVIDENCE.md).

## Validation

L1/L2 verifies starter/relief differentiation, invariant league pitching WAR sum, unchanged default, historic-rights vs quote separation, monotonic high-end pricing, no quote for zero availability and exact split/reload. Run `PYTHONPATH=extracted python tests/valuation_regression.py`.

L3 uses seeds 509 and 510, standard 12 clubs and 143/120 games, three seasons per policy (18 total world-years). Every observed roster retained 624 players. Amounts below are end-of-season-three next-season base salaries in millions of yen. “First” is roster status at the checkpoint; it is not a reconstructed NPB registration-pay cohort.

| Policy | All mean | All median | First median | All P90 | All P99 | All max | Unsigned exits across observed seasons |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 17.32–17.96 | 6–7 | 22 | 46–51 | 86–90 | 111–132 | 148 |
| 1 | 17.35–17.98 | 6–7 | 21–22 | 47–51 | 86–90 | 111–132 | 147 |
| 2 | 26.96–27.67 | 16 | 37–39.5 | 70–77 | 119–124 | 148–172 | 145 |

No FA settlements occurred by year three, as expected under the service rules. An apparent increase in ordinary first-team pay and upper quantiles does not establish accurate salary calibration or a historical-star tail. The JPBPA survey's ¥52.16m mean and ¥20m median cover a different cohort. Policy 2 remains the **comparison candidate**. Neither role baseline nor curve is ready for default use. A role split from usage does not define true replacement value, and a majority cutoff can move a swingman abruptly between baselines. Player-level contract data, several FA-eligible years, team budget consumption and multi-year guarantees, role-specific outcomes and historical/extreme cases are next.

Repeat for each N in 0,1,2: `PYTHONPATH=extracted python tests/simulation_lab.py world --economy-policy 3 --valuation-policy N --seeds 509 510 --workers 2 --years 3 --stats valuation roster market events`. Save/provenance and audition data live in [the raw archive](audits/update6-valuation-candidates.json).

## Ordered development backlog

1. Freeze an FA-year market, compare per-role WAR, opportunity, observed registration, age, rights, salary, budget/guarantees and bid outcomes, and quantify which cases change. Separate pitchers with mixed roles. Before choosing a model, reproduce with multiple seasons of official NPB outcomes and contract evidence rather than adjusting the premium to a global mean. Explore marginal replacement estimated from comparable roster-fringe players and actual relief context.
2. Test the ordinary and upper match conversion against multi-season PA/outs, K, walks, batted-ball and historic distributions; design weapons' availability separately from strength. Prior candidate widened the ordinary tanh divisor from 30 to 36 and tested a diminishing >100 tail; the work is not part of this batch and requires fresh matched validation.
3. Separate immediate, retained, maintenance and development practice effects, and compare fatigue/health and role-matched selection under actual decisions. Preserve analyses and fixed-replay stubs. No practice model changes in this batch.
4. Implement playable unsigned market re-entry with explicit readiness, real vacancies, identity, roster constraints and saved decision. No change in this batch. Do not lower competitive thresholds to raise settlement percentages.
5. Human evaluation and iPhone hardware remain open. Preserve release/r10-rc1 and do not merge main, publish LAB, or implement Update 7.
