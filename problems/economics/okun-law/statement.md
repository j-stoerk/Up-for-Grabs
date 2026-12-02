In 1962 Arthur Okun noticed that U.S. unemployment falls when the economy grows faster than its trend and rises when it grows slower. Okun's law is one of the most cited rules of thumb in macroeconomics. Its slope has drifted over the decades, and recessions do not fit it as neatly as booms. Is the relationship really a straight line, and can a formula in growth alone predict quarters it has never seen?

## What to fit

Each row is one calendar quarter from 1948 to 2025. Predict `change`, the change in the average unemployment rate from the previous quarter in percentage points, from `growth`, the annualized growth rate of real GDP in percent. The two pandemic quarters of 2020, with growth beyond ±12% a year, are left out because they would dominate the score. Read the public training rows in `train.csv`.

## Scoring

Submit a formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include an economic explanation with your submission.

The score is the root mean square error in percentage points. All quarters of a year stay in the same partition, and the server assigns years to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A straight line scores about 0.30 points on the full snapshot. The benchmark target is at most 0.2 points on both scoring partitions.

## Sources

Real GDP (GDPC1) is from the U.S. Bureau of Economic Analysis and the unemployment rate (UNRATE) from the U.S. Bureau of Labor Statistics, both through FRED at the Federal Reserve Bank of St. Louis. Quarters with a missing monthly unemployment figure are left out. The baseline is a least-squares line fitted to the full snapshot. `problems/prepare_more_seeds.py` reproduces the derivation. [GDPC1](https://fred.stlouisfed.org/series/GDPC1) · [UNRATE](https://fred.stlouisfed.org/series/UNRATE)
