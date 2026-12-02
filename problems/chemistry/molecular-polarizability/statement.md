Polarizability measures how easily a molecule's electron cloud deforms in an electric field, and it sets dispersion forces, refractive indices and Raman intensities. Since the 1900s chemists have estimated it by adding up contributions from each atom. Additivity works surprisingly well, but conjugation, rings and strain make the electrons more or less mobile than the sum suggests. Can a formula in atom counts and rings capture those corrections for molecular formulas it has never seen?

## What to fit

Each row is one small organic molecule from QM9, with up to nine heavy atoms among C, N, O and F. Predict `alpha`, its isotropic polarizability computed with density-functional theory (B3LYP/6-31G(2df,p)) in bohr³, from the numbers of carbon, hydrogen, nitrogen, oxygen and fluorine atoms and the number of rings. The snapshot is a fixed one-seventh sample of QM9 selected by hashing molecule IDs. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and computed polarizabilities, in dex. All isomers with the same molecular formula stay in the same partition. The server assigns these formulas to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Atom additivity scores about 0.017 dex, roughly 4%. The benchmark target is at most 0.008 dex on both scoring partitions.

## Sources

QM9 by Raghunathan Ramakrishnan, Pavlo Dral, Matthias Rupp and Anatole von Lilienfeld, released under CC0, as distributed by DeepChem. The baseline's atomic contributions are a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the atom counts with RDKit. [Ramakrishnan et al. 2014](https://doi.org/10.1038/sdata.2014.22)
