In 1911 Hans Geiger and John Nuttall noticed that alpha emitters with more energetic decays live dramatically shorter lives. Gamow explained the trend in 1928 as quantum tunnelling through the Coulomb barrier, the first triumph of quantum mechanics in the nucleus. Half-lives span more than 30 orders of magnitude, and simple tunnelling formulas still miss odd nuclei and shell closures by factors of ten or more. Can one expression predict partial alpha half-lives for elements it has never seen?

## What to fit

Each row is one ground-state nucleus with Z ≥ 52 that has a measured half-life and a known alpha-decay branch in NUBASE2020. Predict `half_life`, the partial alpha half-life in seconds (the total half-life divided by the alpha branching fraction), from the proton number `Z`, the neutron number `N` and `Q`, the alpha-decay energy in MeV from the 2020 Atomic Mass Evaluation. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. A pairing term can use `cos(3.14159265*N)`, which is +1 for even and −1 for odd `N`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and measured half-lives, in dex. Every isotope of an element stays in the same partition, and the server assigns elements to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The Viola–Seaborg systematics score about 1.5 dex on the full snapshot, mostly from hindered odd nuclei. The benchmark target is at most 0.6 dex on both scoring partitions.

## Sources

Half-lives and branching ratios come from NUBASE2020 by Filip Kondev, Meng Wang, W. J. Huang, Sarah Naimi and Georges Audi, and decay energies from AME2020, both distributed by the IAEA Atomic Mass Data Center. The baseline uses the Viola–Seaborg constants of Sobiczewski, Patyk and Ćwiok (1989), fitted to even–even nuclei. `problems/prepare_more_seeds.py` reproduces the derivation. [NUBASE2020](https://doi.org/10.1088/1674-1137/abddae) · [AME2020](https://doi.org/10.1088/1674-1137/abddaf)
