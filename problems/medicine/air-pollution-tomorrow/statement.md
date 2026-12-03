An accurate next-day forecast of fine-particle pollution could give communities more time to plan for severe episodes. Can a short equation improve on carrying today's concentration forward, using only observations available by the end of today?

## The round

The UCI Beijing Multi-Site Air-Quality release combines hourly monitoring at 12 sites with local weather observations. Days need at least 18 hours of complete readings. `today` and `yesterday` are the two preceding daily mean PM2.5 concentrations in µg/m³. `wind` is today's mean wind speed in m/s, `rain` is mean precipitation per recorded hour in mm/h, and `dryness` is the difference between today's mean air temperature and dew point in °C, floored at zero. The target `pm25` is tomorrow's daily mean PM2.5 at the same monitor.

Submit a compact formula for `pm25`. Training covers target days through December 2015. The verifier keeps all stations in each subsequent calendar month together and scores root-mean-square error in µg/m³, which gives large misses more weight. The benchmark measures retrospective forecasts in one monitoring network. Explain when your formula expects pollution to persist or disperse.

[Beijing Multi-Site Air-Quality data](https://doi.org/10.24432/C5RK5G) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
