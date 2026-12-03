Heat and dry soil can combine to reduce maize harvests. Better estimates of the shortfall under different weather patterns could support crop planning and food-supply assessments.

## The round

The Kansas maize panel combines gridded historical yield estimates with growing-season weather. `recent_yield` is the median of at least three available harvests in the five preceding seasons at the same grid cell, in tonnes per hectare. `rain` is the season's precipitation in mm. `heat` counts days above the local 90th-percentile maximum temperature, `dry` counts days below the local 20th-percentile soil moisture, and `compound` counts days meeting both conditions. The archived thresholds use 1981–2010. The target `yield_ha` is the current season's gridded yield estimate in tonnes per hectare.

Submit one formula for `yield_ha` given the season's weather and earlier harvests. The verifier scores root-mean-square error in tonnes per hectare on seasons from 2011–2016, with all grid cells in a given year held out together. Explain what your formula learns about overlapping stress and how you would check that it transfers to other regions or crops.

[Kansas maize panel and methods](https://doi.org/10.5281/zenodo.23279840) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
