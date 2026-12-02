Whether a drug candidate dissolves in water decides whether it can be absorbed at all, so chemists want solubility before a molecule is ever made. In 2004 John Delaney showed that a four-term linear equation, ESOL, does about as well as far more elaborate models. Twenty years of machine learning has improved on it, but not by as much as you might expect. Can a short formula in the same four descriptors beat ESOL on molecular families it has never seen?

## What to fit

Each row is one organic compound from Delaney's solubility set. Predict `logs`, the base-ten log of its measured solubility in moles per litre, from:

- `logp`, the Crippen estimate of the octanol–water partition coefficient
- `mw`, the molecular weight in g/mol
- `rotatable`, the number of rotatable bonds
- `aromatic`, the fraction of heavy atoms that are aromatic

We computed the descriptors from each molecule's SMILES with RDKit. Read the public training rows in `train.csv`.

## Scoring

Submit a formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a chemical explanation with your submission.

The score is the root mean square error in log units. Molecules that share a ring scaffold stay in the same partition, and acyclic molecules are grouped by size. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. ESOL with Crippen log P scores about 1.1 on the full snapshot. The benchmark target is at most 0.7 on both scoring partitions.

## Sources

Measured solubilities come from Delaney (2004), as redistributed in the DeepChem MoleculeNet collection. `problems/prepare_more_seeds.py` reproduces the descriptors. Delaney fitted ESOL with a different log P estimator, so its coefficients are a reference rather than an optimum here. [Delaney 2004](https://doi.org/10.1021/ci034243x) · [MoleculeNet](https://doi.org/10.1039/C7SC02664A)
