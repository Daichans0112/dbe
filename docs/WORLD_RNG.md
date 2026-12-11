# World RNG versions

A career created by this version stores RNG v3. The awakening key contains the original world seed, player ID, year and birth year. The awakening probability, eligibility, category selection, and draw ordering inside the stream are preserved. The original world seed follows the stored checkpoint across both season transition APIs and off-season preview/commit.

An unversioned v2.36/v2.37 save continues with v2 streams, including a pending offseason choice and future advancement. Loading imports the original data without sampling any new stream. V2 and v3 backups can coexist in separate slots. Explicit unknown RNG versions are rejected before the active save is changed. The existing world remains replayable; a new career uses v3.

| Stream | Review and treatment |
|---|---|
| Awakening | Known v2 collision across seeds 3109, 3119, 3121 for pitcher ID 326 and birth year 2010. V3 keys separate them. |
| League games and annual operations | Season + league offsets and the original annual +999 offset allow aliases. V3 derives fixed-width SHA-256 seeds from typed domains, the world seed and the league/year scope. The existing health/trait offsets live below the derived match seed. |
| Lifetime player traits | Latent stats, teaching, catching and temperament used ID alone or ID/year. A generated v3 player's permanent origin seed qualifies these streams before initialization. Saved v2 players retain old keys. Later rookie entry/name generation also uses the original world seed in v3. |
| Technology, mentoring sessions, revival and NPC choices | Keys already include seed and absolute day or year, plus actor/partner/technique when needed. Scope separated from awakening. Ordinary research/transfer probabilities unchanged. |
| Match score replay and checkpoint RNG restore | Intentional reuse of the same state is required for earned-run shadow logic and exact split progression. |
| Sandbox audit/standalone utilities | Fixed seeds intentionally reproduce fixtures. Tests exercise them separately from new v3 career entry points. |
