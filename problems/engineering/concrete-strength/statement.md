Concrete is the most used material on Earth after water, and its strength decides how much of it a structure needs. In 1918 Duff Abrams found that strength falls exponentially as the ratio of water to cement rises. Modern mixes replace part of the cement with blast-furnace slag and fly ash and add superplasticizers, and strength keeps growing for months as the cement hydrates. Can one formula predict the strength of mixes it has never seen?

## What to fit

Each row is one cylinder test from I-Cheng Yeh's high-performance concrete data. Predict `strength`, the compressive strength in MPa, from the mix proportions in kg per cubic metre (`cement`, `slag`, `ash`, `water`, `superplasticizer`, `coarse` and `fine` aggregate) and `age`, the days since casting. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square error in MPa. All tests of the same mix, at every age, stay in the same partition. The server assigns mixes to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Abrams' law with a logarithmic age gain scores about 7.8 MPa on the full snapshot. The benchmark target is at most 4.5 MPa on both scoring partitions.

## Sources

The data are I-Cheng Yeh's concrete compressive strength set from the UCI Machine Learning Repository, used under CC BY 4.0. The baseline's coefficients are a least-squares fit to the full snapshot, so it is a reference, not a held-out result. `problems/prepare_more_seeds.py` reproduces the table. [UCI dataset](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength) · [Yeh 1998](https://doi.org/10.1016/S0008-8846(98)00165-3)
