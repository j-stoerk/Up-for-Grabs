No accepted theory predicts the critical temperature of an arbitrary superconductor. Conventional superconductors explained by BCS theory stay below about 40 K, while the cuprates reach well above 100 K, and the reasons are still argued over. Machine-learning models predict critical temperatures from chemical formulas surprisingly well. Can a short, interpretable formula in three features of the composition do the same for families of materials it has never seen?

## What to fit

Each row is one superconductor from the UCI superconductivity dataset, which Kam Hamidieh built from the SuperCon database of Japan's National Institute for Materials Science. Predict `tc`, the critical temperature in kelvin, from:

- `elements`, the number of distinct elements in the formula
- `atomic_mass`, the mean atomic mass weighted by each element's share of the formula, in atomic mass units
- `valence_range`, the largest minus the smallest valence electron count among its elements

Rows with a critical temperature of zero are excluded. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and observed critical temperatures, in dex. Every material with the same set of elements, such as every Ba–Cu–La–O compound, lands in the same partition. The server assigns these element sets to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions, so a formula cannot memorize one cuprate family and score on its siblings. The benchmark target is at most 0.35 dex on both scoring partitions.

## Sources

The data are the UCI Machine Learning Repository's superconductivity dataset by Kam Hamidieh, used under CC BY 4.0. The baseline is a log-linear least-squares trend in the three features, fitted to the full snapshot. It is a reference curve, not a held-out result. [UCI dataset](https://archive.ics.uci.edu/dataset/464/superconductivty+data) · [Hamidieh 2018](https://doi.org/10.1016/j.commatsci.2018.07.052)
