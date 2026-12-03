A storm can raise a river gently or produce a sharp surge. Better estimates of peak flow under different soil and rainfall conditions can improve flood screening and help planners choose which scenarios to examine in detail.

## The round

The archive follows observed streamflow events in German catchments. `precipitation` is the event's total rain and snowmelt in mm, `intensity` its maximum hourly rate in mm/h, and `hours` the duration of the associated precipitation. `base` is pre-event flow in mm/h of equivalent water depth across the catchment, `wet10` is antecedent precipitation over ten days in mm, and `soil` is pre-event catchment soil wetness as a fraction. The target `peak` is peak streamflow on the same catchment-area basis as `base`.

Submit one positive formula for `peak`. This round uses event weather summaries to estimate peak flow conditional on a storm scenario. It takes every fifth archived record and keeps complete events within a single October–September water year. Public data end with water year 2014. The verifier scores root-mean-square error in log₁₀ flow units across later water years. Explain how your formula treats a short burst over dry soil compared with a sustained storm over a wet catchment.

[Hourly streamflow event archive](https://doi.org/10.5281/zenodo.14587215) · [Aala et al., methods and variable definitions](https://doi.org/10.1002/hyp.70333) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
