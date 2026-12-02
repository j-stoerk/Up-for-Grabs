A kiwi lays an egg a fifth of its own weight; an ostrich egg is under 2% of the mother's. Across birds, egg mass grows roughly as body mass to the power 0.8, so small birds invest relatively more in each egg. Birds that lay large clutches tend to lay smaller eggs, and chicks that hatch helpless need less yolk than chicks that run at once. Can one formula predict egg size for bird families it has never seen?

## What to fit

Each row is one bird species in the Amniote Life History Database. Predict `egg`, the fresh egg mass in grams, from `mass`, the female body mass in grams (or the adult body mass where females are not reported), and `clutch`, the number of eggs per clutch. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a biological explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and recorded egg masses, in dex. Every species of a family stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A single power law in body mass scores about 0.15 dex on the full snapshot. The benchmark target is at most 0.09 dex on both scoring partitions.

## Sources

The Amniote Life History Database by Nathan Myhrvold, Elita Baldridge, Benjamin Chan, Dhileep Sivam, Daniel Freeman and Morgan Ernest, released under CC0. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the selection. [Database](https://doi.org/10.6084/m9.figshare.3563457.v1)
