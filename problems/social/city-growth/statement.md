In 1931 Robert Gibrat proposed that the growth rate of a firm or a city does not depend on its size. If that is true, every city's population is multiplied by a random factor drawn from the same distribution, and size alone says nothing about growth. Economists still argue over whether small cities grow faster, slower or just more erratically than large ones. Can a formula in population alone beat a uniform growth factor on states it has never seen?

## What to fit

Each row is one U.S. place with at least 20,000 residents in the Census Bureau's July 2020 estimate. Predict `later_population`, its July 2025 estimate, from `population`, its July 2020 estimate. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include an explanation of the mechanism your formula assumes.

The score is the root mean square of the differences between the base-ten logs of predicted and observed populations, in dex. The server assigns entire states to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Uniform growth scores about 0.032 dex on the full snapshot. Depending on which states are held out, it scores between about 0.026 and 0.034 dex. The benchmark target is at most 0.02 dex on both scoring partitions, which a formula can reach only if size really does predict growth.

## Sources

Populations come from the U.S. Census Bureau's Vintage 2025 subcounty estimates (summary level 162). The uniform growth factor is the geometric mean of the 2025/2020 ratio over the full snapshot. `problems/prepare_seeds.py` reproduces the derivation. [Census Bureau Population Estimates](https://www.census.gov/programs-surveys/popest.html)
