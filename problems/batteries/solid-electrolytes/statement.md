Solid-state batteries replace the flammable liquid electrolyte with a ceramic or glass that conducts lithium ions. The best sulfides now match liquids, but most candidate materials conduct a million times worse, and nobody can yet tell which from the formula alone. Conductivities in this set span more than ten orders of magnitude. Can a formula in four simple descriptors rank materials from structural families it has never seen?

## What to fit

Each row is one synthesized lithium solid electrolyte in OBELiX with a measured room-temperature ionic conductivity. Predict `sigma` in S/cm from:

- `li`, the fraction of atoms in the formula that are lithium
- `volume`, the unit-cell volume per atom in Å³
- `chalcogen`, the fraction of atoms that are sulfur, selenium or tellurium
- `halogen`, the fraction of atoms that are fluorine, chlorine, bromine or iodine

We computed the descriptors from each entry's composition and lattice parameters. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and measured conductivities, in dex. Every material of a structural family, such as garnets, NASICONs or argyrodites, stays in the same partition. The server assigns families to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Predicting the training mean scores about 2.4 dex. The benchmark target is at most 1.0 dex on both scoring partitions.

## Sources

OBELiX by Félix Therrien and colleagues at the National Research Council Canada and Mila, used under CC BY 4.0. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the descriptors. [OBELiX paper](https://arxiv.org/abs/2502.14234) · [Repository](https://github.com/NRC-Mila/OBELiX)
