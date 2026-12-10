# Update 6 FA trace and external calibration

The candidate trace is optional at stage time and follows the default market clearing branch. It reports role vacancies that never opened, vacancies filled by incumbents, exclusions by existing rights, medical availability, marginal competitive value, strength of competition (same-role players ahead), the bid and affordable terms, budget at clearing, proposals, selected offers, and vacancies won by competing players. Trace rows are evidence events. A single club can generate several rows across levels, slots or rounds, so event counts do not add up to player counts. A replay invariant compares the full existing saved market with the traced outcome.

Run `PYTHONPATH=extracted python tests/fa_market_trace.py checkpoint.json` (optionally add `--player ID` repeatedly). A saved offseason already contains the exact market, so the audit verifies equality. A year-end checkpoint first advances one season with the original decisions. For per-factor isolation use `tests/market_attribution.py`.

## External results

The NPB 2025 12-club regular season had a weighted .2443 batting average and 3.295 runs per team-game; team rates ranged from 2.818 to 3.853. Existing standard DBE decade checkpoints (seed 509 and 510) averaged .2401/.2460 and 3.568/3.715 runs per team-game. A near match in batting average does not imply matching run production; compare K, BB, extra-base production, baserunning and defensive treatment before adjusting the ability curve. [NPB 2025 team batting Central](https://npb.jp/bis/2025/stats/tmb_c.html) and [Pacific](https://npb.jp/bis/2025/stats/tmb_p.html).

A regression of team win share on run differential per game (ties half a win) fit 9.80 runs per win in this sample. Holding out one team at a time, the fitted value produced a mean absolute win-share error of .0172 versus .0163 for the fixed 10-run baseline. Keep 10 in the product for now. This is a single-league-system team-level comparison. It provides no evidence to validate the WAR role split, player replacement value, run weights, or salary coefficients. [NPB pitching Central](https://npb.jp/bis/2025/stats/tmp_c.html) / [Pacific](https://npb.jp/bis/2025/stats/tmp_p.html) and [standings Central](https://npb.jp/bis/2025/stats/std_c.html) / [Pacific](https://npb.jp/bis/2025/stats/std_p.html).

Reproduce via `python tests/run_environment_audit.py docs/audits/npb-2025-run-environment.json`. Next stage must use several NPB seasons and individual batting/pitching/fielding records plus rights, comparable roster exposure and matched contract data. The official team sources cannot validate the salaries of typical everyday fielders, starters, or relievers individually.

## Open implementation

The playable unsigned state needs an explicit roster/registration model, auditable player choice, save/reload, market re-entry, simultaneous budget/slot accounting and separate retirement/archive rules. Merely toggling willingness on the current archive would leave a player unable to return. This batch does not change that behavior. Also open: natural-world rare tool incidence, ordinary- and upper-band ability conversion including specialized hitters and pitchers, and matched tests for immediate, cumulative, maintenance and developmental training effects. No coefficient changes were made based on the single-season external comparison.
