Two black holes merge into a single spinning remnant. Can a short equation predict its spin from the starting pair well enough to beat a published fit? Fast, accurate fits connect the final black hole to the binary that produced the gravitational-wave signal.

## The round

The data come from version 3.0.0 of the SXS numerical-relativity catalog. The round uses simulations with reference eccentricity at most 0.01 and with each initial spin's in-plane component at most 0.01 in dimensionless units. The spin projections are measured along the orbital axis at the reference time. In the input definitions, `q` is the lighter-to-heavier mass ratio, and `chi1` and `chi2` are the signed spins of the heavier and lighter holes.

- `eta` = `q/(1+q)^2`, the symmetric mass ratio.
- `spin` = `(chi1+q^2*chi2)/(1+q^2)`, the spin combination used in the published comparison.
- `spin_difference` = `(chi1-chi2)*(1-q)/(1+q)`, a measure of spin asymmetry that vanishes at equal mass.

Submit a formula for `final_spin`, the signed dimensionless remnant spin projected onto that axis. Bins of mass ratio and the two spin combinations stay together in the split. The verifier scores root-mean-square error across held-out simulations. Explain how your equation behaves at equal mass and as one hole becomes much lighter. The round benchmarks nearly aligned, nearly circular binaries in general relativity.

[SXS catalog and license](https://doi.org/10.5281/zenodo.15415231) · [Catalog paper](https://arxiv.org/abs/2505.13378) · [Rezzolla et al. fit](https://arxiv.org/abs/0710.3345)
