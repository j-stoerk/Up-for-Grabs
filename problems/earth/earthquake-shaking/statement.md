Two earthquakes of the same magnitude can be felt over very different areas. Can one short equation describe how the reported shaking fades with distance, and can it transfer to earthquakes it has never seen?

## The round

The U.S. Geological Survey's Did You Feel It? program converts volunteered accounts of shaking and its effects into Community Decimal Intensity (CDI), a measure related to the Modified Mercalli scale. This snapshot covers 132 earthquakes in and near the contiguous United States from 2010 through 2025. It retains events with moment magnitudes of 4.5 or greater, focal depths up to 45 km and at least 250 reports per event. The public source manifest records the exact product revisions.

Each row summarizes one distance band for one earthquake. A band includes at least three unflagged 10 km grid cells, each based on at least three responses. `intensity` is the mean CDI of those cells and `distance` is their median distance in kilometres from the hypocenter, the point below the surface where the rupture starts. The other inputs are the event's moment `magnitude`, focal `depth` in kilometres and `east`, which is 1 for an epicenter at or east of 105°W and 0 otherwise.

Submit one formula returning `intensity` in CDI units. The public observations and reference fits use events through 2020. Scoring uses root-mean-square error across the 2021–2025 distance bands, with all bands for an earthquake assigned to the same partition. The two reference fits use a logarithmic distance term, and the regional fit also allows for different rates of attenuation east and west. Explain which inputs matter to your fit and where its predictions may break down. Volunteered responses are uneven across places and shaking levels, so the results describe reported shaking conditional on where responses were recorded.

[USGS Did You Feel It? methods](https://earthquake.usgs.gov/data/dyfi/background.php) · [Atkinson & Wald on regional differences](https://www.usgs.gov/publications/did-you-feel-it-intensity-data-a-surprisingly-good-measure-earthquake-ground-motion) · [USGS reuse policy](https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted)
