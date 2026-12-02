In 1825 Benjamin Gompertz noticed that after early adulthood the risk of dying roughly doubles every eight years. Gompertz's law is one of the most robust regularities in biology. Yet it misses infant mortality, the young-adult accident hump and the slowdown at the oldest ages, and demographers still use eight-parameter curves to describe a single life table. Can one formula, told only a population's life expectancy, reproduce the whole age pattern of mortality for populations it has never seen?

## What to fit

Each row is one year of age, from 0 to 99, in one of ten 2022 United States life tables: male and female for the Hispanic, non-Hispanic American Indian and Alaska Native, Asian, Black and White populations. Predict `qx`, the probability that someone who reaches that age dies before their next birthday, from `age`, `female` (1 for female tables) and `e0`, the life expectancy at birth of the table's population. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include an explanation of the mechanisms your formula assumes.

The score is the root mean square of the differences between the base-ten logs of predicted and tabulated probabilities, in dex. Each life table stays in one partition. The server assigns the ten tables to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A Gompertz line whose level shifts with life expectancy scores about 0.26 dex. The benchmark target is at most 0.1 dex on both scoring partitions.

## Sources

The life tables are from *United States Life Tables, 2022* by Elizabeth Arias and Jiaquan Xu, National Vital Statistics Reports, National Center for Health Statistics. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the extraction. [NCHS life tables](https://www.cdc.gov/nchs/products/life_tables.htm) · [Gompertz 1825](https://doi.org/10.1098/rstl.1825.0026)
