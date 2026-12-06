# Catalog status

The catalog contains 144 playable rounds. The published statements specify provenance, verification, and score direction.

On 2 December 2026, 100 open certificate rounds were added. They include 30 constant-weight code bounds, 25 Ramsey lower bounds, 17 cage upper bounds, and 28 strongly regular graph existence questions. The source values are pinned in `research_bounds.json`. Run `python problems/prepare_research_bounds.py --check` to verify that the generated entries match the snapshot. The checker scores constructions against the pinned target. The status below tracks additional work in section 8 of `PLAN.md`.

| Planned problem | Current state |
|---|---|
| Solar-cycle forecasting and ENSO | Playable archival rounds. A prospective round requires forecasts frozen before the targets are published. |
| Exoplanet radius valley | The mass–radius problem is playable. The valley needs an occurrence sample corrected for detection completeness and a rule for scoring the gap. |
| Nuclear binding and aftershocks | Playable group holdouts. New-isotope and future-sequence rounds require separate frozen releases. |
| Seasonal flu and grid load | Define forecast issue dates and eligible inputs, then pin observation vintages. |
| Brain/neuron scaling and FlyWire wiring | Pin measurements from documented projection and sampling protocols, with biological or anatomical groups held out. |
| Gaia wide binaries, LVK black-hole masses, and Auger anisotropy | Pin vetted release files and validate selection or exposure corrections before scoring. |
| PDB temporal round | Choose and review a specific property and prospective split. |
| Firm rank-size, lexical change, and citation growth | Pin licensed corpus vintages and define entity or temporal splits. City rank-size and scaling are playable. |
| Fatigue, granular rheology, turbulence, battery life, and electromigration | Pin redistributable measurements and hold out entire test conditions, specimens, or flows. |
| Chip placement and CPU SIMD | Build private benchmark harnesses with independent correctness checks. SAT and TSP have playable private-instance rounds. |
| BB(6) | Requires a pinned certificate verifier before accepting submissions. Erdős–Straus, union-closed sets, Collatz, Goldbach, twin primes, Legendre, near-square primes and odd perfect numbers are playable Lean rounds with statements from Formal Conjectures. |
| Chromatic number of the plane | Validate unit distances exactly and verify a coloring or a certified lower-bound proof. |
| GPU kernels | Needs an isolated GPU runner. |
