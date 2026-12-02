How much a building must be heated depends on how much skin it has for its volume, how tall it is and how much of that skin is glass. Architects estimate it early, long before a detailed simulation is possible. Can one formula in eight design parameters predict the heating load of building shapes it has never seen?

## What to fit

Each row is one of 768 simulated residential buildings from Athanasios Tsanas and Angeliki Xifara, all with the same volume and materials but twelve different shapes. Predict `heating`, the annual heating load in kWh per square metre, from the relative compactness, the surface, wall and roof areas, the overall height, the orientation, the glazing area as a fraction of floor area and the glazing distribution. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square error in kWh per square metre. Every variant of a building shape stays in the same partition, so the formula is tested on shapes it has not seen. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A linear trend in height and glazing scores about 3.7 kWh/m² on the full snapshot. The benchmark target is at most 1.2 kWh/m² on both scoring partitions.

## Sources

The energy efficiency dataset by Athanasios Tsanas and Angeliki Xifara in the UCI Machine Learning Repository, used under CC BY 4.0. The loads come from Ecotect building simulations. The baseline is a least-squares fit to the full snapshot. [UCI dataset](https://archive.ics.uci.edu/dataset/242/energy+efficiency) · [Tsanas & Xifara 2012](https://doi.org/10.1016/j.enbuild.2012.03.003)
