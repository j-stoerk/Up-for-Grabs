Every atom and ion has a ladder of ionization energies, from 5 eV for the outer electron of sodium to more than 100 keV for the last electron of uranium. Bohr's hydrogen formula, with the nuclear charge partly screened by the inner electrons, captures the overall shape. Slater's 1930 screening rules make it a recipe, but neither gets the details of shells and subshells right. Can one formula predict the ionization energy of any atom or ion of an element it has never seen?

## What to fit

Each row is one atom or positive ion in the NIST Atomic Spectra Database. Predict `energy`, the energy in eV that removes one electron from its ground state, from:

- `Z`, the nuclear charge
- `electrons`, the number of electrons before ionization
- `n` and `l`, the principal and orbital quantum numbers of the outermost occupied subshell in the ground configuration (l = 0, 1, 2 and 3 for s, p, d and f)

Measured values and the database's theoretical values are included. Its semi-empirical extrapolations, shown in square brackets, are not. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and tabulated energies, in dex. Every ion of an element stays in the same partition, and the server assigns elements to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The fully screened hydrogen formula scores about 0.3 dex. The benchmark target is at most 0.08 dex on both scoring partitions.

## Sources

Ionization energies from the NIST Atomic Spectra Database, retrieved on 2 December 2026 with the query recorded in `problems/prepare_more_seeds.py`. [NIST ASD](https://physics.nist.gov/asd) · [Kramida et al.](https://doi.org/10.18434/T4W30F)
