Satellites have measured sea-surface height for more than three decades. Can a short equation fit the early record and improve on a constant-acceleration trend in later years?

## The round

The NOAA satellite series covers ocean between 66°S and 66°N. The seasonal signal has been removed in the upstream product. For this round, overlapping mission measurements at an identical time are averaged first, then observations within each calendar year are averaged. `years` is the annual midpoint measured from the beginning of 1993, and `level` is sea-level anomaly in millimetres on NOAA's reference scale. The full-year snapshot spans 1993–2024.

Submit one formula returning `level` from `years`. Both the linear and quadratic reference curves were fitted using 1993–2016, the public period. The verifier scores root-mean-square error in millimetres over held-out years from 2017–2024. The upstream series is public, so treat this as a retrospective benchmark. Explain the time dependence of your model and interpret it over the period covered by the observations.

Altimetry data are provided by the NOAA Laboratory for Satellite Altimetry. [NOAA record](https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/LSA_SLR_timeseries_global.php) · [Nerem et al., satellite-era acceleration](https://doi.org/10.1073/pnas.1717312115)
