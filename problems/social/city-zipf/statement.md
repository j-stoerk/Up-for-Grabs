Rank a country's cities by population and the second-largest tends to be about half the size of the largest, the third about a third, and so on. This rank–size rule, usually credited to Felix Auerbach and George Kingsley Zipf, holds surprisingly well for many countries but bends at both ends. Does it hold within a single U.S. state, and what replaces it where it fails?

## What to fit

Each row is one place with at least 20,000 residents in the Census Bureau's July 2020 estimate, in a state that has at least ten such places. `rank` is its rank within its state by July 2025 population, and `relative_size` is its 2025 population divided by that of the state's largest place. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula in `rank` with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include an explanation of the mechanism your formula assumes.

The score is the root mean square of the differences between the base-ten logs of predicted and observed relative sizes, in dex. The server assigns entire states to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Pure Zipf scores about 0.33 dex on the full snapshot. The benchmark target is at most 0.25 dex on both scoring partitions.

## Sources

Populations come from the U.S. Census Bureau's Vintage 2025 subcounty estimates (summary level 162). `problems/prepare_seeds.py` reproduces the derivation. [Census Bureau Population Estimates](https://www.census.gov/programs-surveys/popest.html)
