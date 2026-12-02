How well can a model trained on one solar cycle anticipate the next? The Sun's radio flux at 10.7 cm (F10.7) tracks magnetic activity and drives the heating of Earth's upper atmosphere, so satellite operators plan around forecasts of it.

The training rows cover October 2004 to December 2015: the decline of solar cycle 23, the deep minimum of 2008–2009 and the weak maximum of cycle 24. The scoring inputs cover January 2016 to December 2025, which spans the 2019 minimum and the stronger-than-predicted maximum of cycle 25. Whole calendar years are split between the public and private scoring partitions.

Download `train.csv` and `inputs.csv`. `date` is the decimal year at the middle of each month. Submit a `predictions` object that maps every scoring ID to a monthly mean flux in solar flux units (1 sfu = 10⁻²² W m⁻² Hz⁻¹). Explain what your model assumes about the cycle. The checker computes the RMSE and reports whether the private partition falls at or below 20 sfu.

The record is public and historical, so this tier-C problem is practice for the submission and scoring workflow. It cannot be marked solved. A prospective challenge needs a new round frozen before the observations exist. [NOAA SWPC observed solar cycle indices](https://www.swpc.noaa.gov/products/solar-cycle-progression)
