# Update 6 playable unsigned career

On a new browser career using economy policy 2 or 3, a player with a market decision can choose to continue without a club when there is no offer, or decline all offers and continue. Existing saves without `career_reentry` retain their prior settlement behavior. The player may also choose retirement. Normal renewal and multi-club comparison retain the saved market and the existing room/selection checks.

- The unsigned state does not consume a roster slot, register service, produce match statistics, or earn a club salary. A year's aging is settled once. Club training and rest controls are unavailable in this state. Remaining contractual guarantees stay in the ledger and continue paying from the responsible club.
- Simulate the world until the next offseason. The same player ID enters the domestic open market using real vacancies, observable valuation, current payroll constraints, and the existing bounded clearing. The former club can bid after a full unsigned season. Return is neither mandatory nor guaranteed.
- Market delegation still processes routine renewals, but it stops for a human unsigned decision or re-entry negotiation. Unsuccessful attempts can be repeated, or the player can retire. A declined contract frees the reservation for the existing alternatives to use.
- HOME, WORLD, EVENTS, notifications and career records distinguish unsigned from retired. Existing NPC career exit behavior is maintained. Independent baseball, open tryout-specific activity, and special camps are outside this implementation.
- The legacy Policy 2 guarantee behavior remains on old saves. With the new flag, remaining guarantees also survive voluntary exit, as in policy 3.

## Candidate model boundary

Institutional economics (policy 3) now implements `market_model.InstitutionalValuation.forecast` returning rate, delivered expected WAR, health, uncertainty, and `.terms` returning candidate salary/term pairs. The contract market owns the input context, renewal floor, budget, vacancies, preferences, choices and settlement. Do not move those responsibilities into replacement formulas. Existing numerical candidates and provisional parameters are retained. Batch integration of externally calibrated values should preserve saved model selectors, test old saves and compare offers on identical market state.

## Verification and remaining work

`PYTHONPATH=extracted python tests/career_reentry_regression.py` covers policies 2 and 3, an expired/declined offer, a guarantee-bearing release, explicit retirement, repeat attempts, actual return and decision save/reload. It checks 104 active contracts in two clubs, retained guarantee payments, nonnegative room, age and prior stats, both market auto and manual paths, and same-ID return. The controlled fixture intentionally forces a release and a later vacancy to verify the workflow. Headless natural seed 509 checked one standard season and 624 active players. The existing policy-3 legacy checkpoint matches its archived normalized replay hash.

Keep deeper naturally occurring unsigned careers, mobile hardware, and human walkthroughs open. P1 backlog includes meaningful unsigned-season activities, improved season delegation with a reason for each stop, side-by-side offer and guarantee histories, useful feedback in farm seasons, and long-history profiling. Preserve r10-rc1 and all publication gates.
