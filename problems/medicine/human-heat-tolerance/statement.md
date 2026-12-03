Humid air slows the evaporation of sweat. How do air temperature, age cohort, and minimal activity affect the humidity at which the body starts accumulating heat in a controlled laboratory trial?

## The round

The PSU HEAT Project increased the humidity in a chamber while holding air temperature fixed. The researchers recorded the ambient water vapor pressure at the inflection where participants' core temperatures began a sustained rise. This benchmark uses 160 trials from 86 participants at nominal chamber temperatures of 34, 36, 38, and 40 °C.

Use `temperature` in °C, the binary cohort `older`, and the binary condition `minimal_activity` to predict `vapor_pressure` in kPa. The older cohort contributed seated-rest and minimal-activity trials. The younger cohort contributed minimal-activity trials only. The snapshot converts mmHg to kPa and keeps repeated trials from any participant in one split.

Submit a compact formula. The verifier scores its root-mean-square error on held-out participants. The fixed 30 °C wet-bulb curve is a comparison that uses air temperature alone. Explain what accounting for cohort and activity adds over that curve within the observed chamber conditions. The measured outcome is a laboratory heat-balance transition, distinct from an individual exposure limit or a diagnosis of heat illness.

[Wolf et al., chamber study](https://doi.org/10.1038/s43247-023-01159-9) · [PSU HEAT workbook](https://doi.org/10.5281/zenodo.10197956) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [FAO psychrometric relation](https://www.fao.org/4/X0490E/x0490e07.htm)
