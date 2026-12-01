# Catalog and UI checkpoint

The GitHub branch `catalog-ui-checkpoint` preserves the implementation work for resuming from another drive. The live deployment uses `main`.

The shared header now gives Search and Account the same height and links to the Tour. The footer displays a centered copyright year. The homepage ends its catalog with a Contribute card. Verify these changes in a browser at desktop and mobile widths, including the header at intermediate widths. The working tree also had site and leaderboard edits when this pass began, and this checkpoint includes them.

The current app has 11 playable problem entries. `problems/prepare_seeds.py` and the derived CSV snapshots under `ufg/data/sources/` prepare seven more entries. Next, add their problem specifications and statements with the committed SHA-256 digests, fit and check baselines, and exercise each through the API and problem page:

- NOAA SWPC solar radio flux, using an archived forecast exercise.
- USGS Ridgecrest aftershock rates in six-day windows.
- Census 2025 vintage U.S. city growth and city rank-size scaling.
- AnAge mammalian lifespan and metabolic allometry. Credit the Human Ageing Genomic Resources under CC BY 3.0.
- UCI superconductivity, grouped by distinct element sets. Credit Kam Hamidieh under CC BY 4.0.

Mark forecasts built from public historical observations as practice. The catalog should keep the rest of the problems in section 8 of `PLAN.md` pending until they have an appropriate dataset, checker, or mathematical review.

The problem page scene modules are already in place. Finish the tier-2 Canvas tour, record wash and row transition, playground score and residual interpolation, matched card navigation, and the explained reveal. Verify the static page and reduced-motion state, then run `uv run --extra verifier pytest -q`.

Local runtime data and credentials stay outside Git. Existing Render services retain their live state.
