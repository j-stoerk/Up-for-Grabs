In 1975 Samuel Preston plotted life expectancy against income per person and found a curve that rises steeply for poor countries and flattens for rich ones. He also found that the whole curve shifts upward over time: at the same income, people live longer each decade, thanks to vaccines, antibiotics and public health. How much of a country's life expectancy do income and time explain, and what shape does the curve really have?

## What to fit

Each row is one country in one year: every tenth year from 1960 to 2010, plus 2019, the last year before the pandemic. Predict `life`, life expectancy at birth in years, from `gdp`, GDP per capita in constant international dollars adjusted for purchasing power, and `year`. Read the public training rows in `train.csv`.

## Scoring

Submit a formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include an explanation of the mechanisms your formula assumes.

The score is the root mean square error in years. All years of a country stay in the same partition, and the server assigns countries to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A log-income curve with a linear time trend scores about 6.0 years on the full snapshot. The benchmark target is at most 4.5 years on both scoring partitions.

## Sources

The series is Our World in Data's life expectancy versus GDP per capita, which combines UN World Population Prospects with the Maddison Project Database, used under CC BY 4.0. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the derivation. [Preston 1975](https://doi.org/10.1080/00324728.1975.10410201) · [Our World in Data](https://ourworldindata.org/life-expectancy)
