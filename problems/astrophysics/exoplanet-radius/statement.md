Small planets grow denser as they grow heavier, while giant planets all end up about the size of Jupiter. Many giants close to their stars are puffed up beyond what standard cooling models allow, and the cause of this radius inflation is still debated. Can one expression in mass and received starlight predict radii around stars it has never seen?

## What to fit

Each row is one confirmed planet with a measured true mass (not a minimum mass) and a measured radius, both known to within 30%. Predict `radius` in Earth radii from `mass` in Earth masses and `flux`, the stellar energy it receives relative to Earth. Read the public training rows in `train.csv`.

We keep masses from 0.1 to 4,000 Earth masses (about 13 Jupiter masses, near the deuterium-burning limit) and insolation from 0.001 to 100,000 times Earth's. The noise-floor indicator is the RMS of the quoted radius uncertainties on the training rows, in dex.

## Scoring

Submit a positive real formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Minimum and maximum can be written with `abs`: `max(a, b) = (a + b + abs(a - b))/2`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and observed radii, in dex. The server assigns entire planetary systems to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions, so sibling planets never straddle a split. The benchmark target is at most 0.07 dex on both scoring partitions.

## Sources

The planets are a snapshot of the NASA Exoplanet Archive's Planetary Systems Composite table taken on 1 December 2026. The pinned query and file are recorded with the problem. The baseline is the probabilistic relation of Jingjing Chen and David Kipping, restricted to its Terran, Neptunian and Jovian regimes and evaluated at its mean. This research uses the NASA Exoplanet Archive, which is operated by the California Institute of Technology under contract with NASA. [NASA Exoplanet Archive](https://doi.org/10.26133/NEA13) · [Chen & Kipping 2017](https://doi.org/10.3847/1538-4357/834/1/17)
