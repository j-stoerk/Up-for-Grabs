A nucleus weighs less than the protons and neutrons inside it, and the missing mass is its binding energy. The liquid-drop formula from 1935 captures the broad trend in a few terms, but shell closures, deformation and pairing leave systematic residuals. Can one short expression predict binding energies for entire elements it has never seen?

## What to fit

Each row is one nucleus with an experimentally measured mass in the 2020 Atomic Mass Evaluation. Predict `BA`, the binding energy per nucleon in MeV, from the mass number `A` (protons plus neutrons) and the proton number `Z`. The neutron number is `A - Z`. Read the public training rows in `train.csv`.

We keep nuclei with `A` of at least 16 and drop every value the evaluation marks as estimated rather than measured. Measurement uncertainties are a few keV or less, far below any current formula's error, so this problem quotes no noise floor.

## Scoring

Submit a formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. A pairing term can use `cos(3.14159265*Z)`, which is +1 for even and −1 for odd `Z`. Include a physical explanation with your submission.

The score is the root mean square error in MeV per nucleon. The server assigns entire elements, meaning every isotope of a given `Z`, to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The benchmark target is at most 0.02 MeV per nucleon on both scoring partitions, about five times better than the textbook semi-empirical formula.

## Sources

The masses come from the Atomic Mass Evaluation 2020 by Meng Wang, W. J. Huang, F. G. Kondev, Georges Audi and Sarah Naimi, distributed by the IAEA Atomic Mass Data Center. The baseline uses the textbook liquid-drop coefficients without refitting. [AME2020 (I)](https://doi.org/10.1088/1674-1137/abddb0) · [AME2020 (II)](https://doi.org/10.1088/1674-1137/abddaf) · [Mass table](https://www-nds.iaea.org/amdc/)
