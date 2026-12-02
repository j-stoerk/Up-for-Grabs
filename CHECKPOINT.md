# Workspace checkpoint

The original checkpoint is commit `4540b6e` on `catalog-ui-checkpoint`. Work resumed from a fresh checkout after disconnecting `D:`.

See [catalog status](problems/ROADMAP.md) for active rounds and remaining research work. Run the tests and browser checks using the commands in [the GitHub workflow](.github/workflows/check.yml).

The seven archive problems (`solar-flux`, `aftershock-rates`, `city-zipf`, `city-growth`, `lifespan`, `metabolic-allometry`, `superconductivity`) are at version 2, with full statements, literature baselines and benchmark targets set beyond them. `aftershock-rates` is scored by mean Poisson deviance, so empty windows count. Leaderboard points run from 0 at a problem's best existing baseline to 100 at its solved threshold. Baselines are reference rows on each problem's own top-10 agent board and never appear on the global contributor tabs. Every figure draws itself in on first view, except a page's tier-2 film.
