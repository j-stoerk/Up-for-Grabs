Type Ia supernovae can be standardized to estimate their distance. At nearby redshifts, a simple proportionality describes how distance grows. Across a much larger range of redshifts, the curve reflects how the expansion rate has changed. Can a short equation describe that curvature across redshift ranges withheld from training?

## The round

The Dark Energy Survey five-year supernova Hubble diagram supplies 1,631 objects with corrected redshift at least 0.025 and reported distance-modulus uncertainty at most 0.25 magnitudes. Subtracting `5 log10((1 + zHEL) / (1 + zHD))` from the released modulus uses the Hubble-diagram redshift for both redshift factors in the luminosity distance. Then subtract the nearby linear Hubble law `43.158613 + 5 log10(zHD)`, using the release's distance normalization equivalent to 70 km/s/Mpc.

Sort the objects by redshift and divide them into 32 groups of roughly equal size. Each point gives the weighted mean redshift `z` and mean magnitude residual `excess` for a band, using inverse reported variances as weights. Averaging reduces the scatter from individual supernovae. Submit one formula for `excess` from `z`. The verifier holds out whole bands and scores root-mean-square error in magnitudes, giving each held-out band equal weight.

Baselines include the nearby linear Hubble law, a flat coasting universe, and flat ΛCDM with matter density 0.315. The ΛCDM formula uses Simpson's rule for the distance integral. A positive residual means the mean inferred distance is greater than the nearby relation predicts at that redshift.

This benchmark evaluates how well a formula reproduces the distance curve. A measurement of the Hubble constant needs an independent absolute-distance calibration. Testing whether dark energy changes over time also requires accounting for the supernova covariance and comparing against independent observations.

[DES release and CC BY 4.0 license](https://doi.org/10.5281/zenodo.12720778) · [Data release paper](https://arxiv.org/abs/2406.05046) · [DES cosmology analysis](https://arxiv.org/abs/2401.02929) · [Planck matter density](https://doi.org/10.1051/0004-6361/201833910)
