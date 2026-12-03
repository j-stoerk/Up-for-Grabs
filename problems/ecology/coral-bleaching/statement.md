Reefs with similar exposure to a marine heatwave can bleach at very different rates. Can a compact equation trained on surveys from some reef regions predict the percentage bleached in other regions?

## The round

The observations come from Reef Check transects archived by BCO-DMO, with NOAA CoRTAD sea-surface temperature metrics. `heat` is the accumulated thermal-stress anomaly over the preceding 12 weeks, counting weeks at least 1 °C above the climatological warm-week temperature. `anomaly` is the survey week's sea-surface temperature minus the climatology for that week. `depth` is survey depth in metres. The target `bleached` is the mean percentage bleached across the survey's four transect segments.

Submit one formula for the percentage bleached. Whole marine ecoregions are held out together, and the score is root-mean-square error in percentage points. Explain how the formula responds to prolonged heat or deeper surveys. This benchmark uses bleaching observations from 1998–2017. It measures survey-level bleaching, which can resolve without coral mortality.

[BCO-DMO observations and data attribution](https://erddap.bco-dmo.org/erddap/info/bcodmo_dataset_773466/index.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Sully et al.](https://doi.org/10.1038/s41467-019-09238-2)
