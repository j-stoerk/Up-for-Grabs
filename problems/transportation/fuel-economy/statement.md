Bigger engines burn more fuel, and cars have grown more efficient over the decades, but the details have changed with fuel injection, turbocharging and stricter test cycles. Can one formula in engine size, cylinder count and model year predict the rated fuel economy of every gasoline car from manufacturers it has never seen?

## What to fit

Each row is one gasoline model in the U.S. EPA fuel economy database from 1984 to 2026, without hybrids, electric or alternative-fuel vehicles. Predict `mpg`, the combined city and highway rating in miles per US gallon, from the engine `displacement` in litres, the number of `cylinders` and the model `year`. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a engineering explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and rated fuel economy, in dex. Every model of a manufacturer stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A power law in displacement with a yearly trend scores about 0.052 dex on the full snapshot. The benchmark target is at most 0.035 dex on both scoring partitions.

## Sources

The fuel economy data are published by the U.S. Environmental Protection Agency and the Department of Energy on fueleconomy.gov. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the selection. [fueleconomy.gov](https://www.fueleconomy.gov/feg/download.shtml)
