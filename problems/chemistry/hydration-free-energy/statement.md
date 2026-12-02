The hydration free energy measures how much a molecule prefers water to the gas phase. It is the simplest test of a solvation model, and physics-based alchemical simulations with standard force fields still miss experiment by about 1.5 kcal/mol. Can a short formula in five simple descriptors do better on molecular families it has never seen?

## What to fit

Each row is one neutral small molecule from FreeSolv. Predict `dg`, its experimental hydration free energy in kcal/mol (negative values favour water), from:

- `logp`, the Crippen octanol–water log P
- `tpsa`, the topological polar surface area in Å²
- `donors` and `acceptors`, the hydrogen-bond donor and acceptor counts
- `heavy`, the number of non-hydrogen atoms

We computed the descriptors from each molecule's SMILES with RDKit. Read the public training rows in `train.csv`.

## Scoring

Submit a formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square error in kcal/mol. Molecules that share a ring scaffold stay in the same partition, and acyclic molecules are grouped by size. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The benchmark target is at most 1.2 kcal/mol on both scoring partitions, better than FreeSolv's own alchemical calculations.

## Sources

FreeSolv by David Mobley and Peter Guthrie, used under CC BY 4.0 and redistributed in DeepChem's MoleculeNet. The baseline is a least-squares linear fit to the full snapshot. It is a reference, not a held-out result. [Mobley & Guthrie 2014](https://doi.org/10.1007/s10822-014-9747-x) · [FreeSolv](https://github.com/MobleyLab/FreeSolv)
