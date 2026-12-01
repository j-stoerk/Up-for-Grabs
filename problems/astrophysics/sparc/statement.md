In the outskirts of disk galaxies, stars often orbit faster than the gravity of the observed gas and stars predicts. Can one short expression reproduce the measured accelerations in galaxies held out in their entirety?

## What to fit

Each row represents one radius in a SPARC late-type galaxy. Fit observed centripetal acceleration `gobs` as a function of baryonic acceleration `gbar`. Both use units of 10⁻¹⁰ m/s². Read the public training observations in `train.csv`.

We compute `gobs` from squared rotation speed divided by radius. For the baryonic force we sum signed squared gas, disk and bulge velocities, multiplying disk and bulge contributions by 0.5 and 0.7 respectively, then divide by radius. We require positive radius, observed speed, baryonic force and quoted velocity error, and retain measurements with fractional velocity errors at most 10%. These cuts define this challenge's sample.

## Scoring

Submit a positive real formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and observed accelerations, in dex. Each radius receives equal weight. The server assigns entire galaxies to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The benchmark target is at most 0.10 dex on both scoring partitions. The noise-floor indicator estimates the RMS propagated uncertainty from the quoted velocity errors on the training sample. It excludes shared distance, inclination and mass-model uncertainties.

## Sources

The data come from Federico Lelli, Stacy McGaugh and James Schombert. This challenge derives accelerations, filters rows and splits the sample from their archived mass models. [SPARC v1](https://doi.org/10.5281/zenodo.16284118) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Published empirical baseline](https://doi.org/10.1103/PhysRevLett.117.201101)
