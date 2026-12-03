How much electricity will the grid need at its busiest hour tomorrow? Better peak forecasts can help operators schedule generation, storage and demand response in time for high-load periods.

## The round

Use the national demand and population-weighted temperature series from the Polish electricity market archive. The target `peak` is the maximum hourly mean load in GW on the forecast day. `yesterday` and `last_week` are the peaks one and seven days before the forecast day. `temperature` and `prior_temperature` are the mean temperatures on those two dates in °C. `weekend` is 1 if the forecast day is a Saturday or Sunday and 0 otherwise. The round uses complete 24-hour days from the supplied timestamps, with exactly one record per hour. Days with missing or repeated hours are excluded.

Submit a formula for `peak` using the past observations and calendar flag. Public rows have forecast dates before 3 March 2025. All subsequent rows from the same Monday–Sunday week stay together during scoring. The verifier uses root-mean-square error in GW across the held-out days. Explain what changes in your forecast when yesterday's peak and last week's peak disagree.

[Polish electricity data archive](https://doi.org/10.5281/zenodo.20818296) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
