In 1974 Hermann Rahn and Amos Ar found that a bird egg's incubation time grows only as the fifth root of its mass: an ostrich egg two thousand times heavier than a hummingbird's takes just three times as long. Reptile eggs develop at the temperature of their surroundings rather than a parent's body and take far longer. Can one formula cover both, for families it has never seen?

## What to fit

Each row is one bird or reptile species in the Amniote Life History Database with a recorded egg mass and incubation period. Predict `days`, the incubation time, from `egg`, the egg mass in grams, and `reptile` (1 for reptiles, 0 for birds). Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a biological explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and recorded incubation times, in dex. Every species of a family stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Rahn and Ar's bird law scores about 0.28 dex on the full snapshot, mostly because it misses the reptiles. The benchmark target is at most 0.09 dex on both scoring partitions.

## Sources

The Amniote Life History Database by Nathan Myhrvold and colleagues, released under CC0. The baseline is Rahn and Ar's 1974 relation for birds, I = 12.03 W^0.217 with W in grams. `problems/prepare_more_seeds.py` reproduces the selection. [Database](https://doi.org/10.6084/m9.figshare.3563457.v1)
