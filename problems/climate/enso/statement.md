How accurately can you estimate three-month sea surface temperature anomalies in the equatorial Pacific using a historical record?

The Oceanic Niño Index measures the running three-month anomaly in the Niño 3.4 region. Training covers 1950–2015. The scoring inputs cover 2016–2025. Each ID identifies the year and overlapping three-month season. The month is the center month of that season.

Download `train.csv` and `inputs.csv`. Submit a `predictions` object mapping every scoring ID to one finite anomaly in degrees Celsius. Explain the information your model used. The checker computes RMSE and reports whether the private split falls at or below 0.50 °C.

The index is public and historical. This tier-C exercise supports practice in the submission and scoring workflow. A prospective challenge requires a new round frozen before its observations are published. [NOAA Climate Prediction Center observations](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt)
