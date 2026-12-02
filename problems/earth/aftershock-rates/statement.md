After a large earthquake, the rate of aftershocks falls roughly as one over the elapsed time. Fusakichi Omori noticed this in 1894, and Tokuji Utsu generalized it to a power law with an exponent near one. Real sequences are lumpier: large aftershocks start their own sequences, and the background rate takes over eventually. Can a short formula in elapsed time capture two years of aftershocks better than the Omori–Utsu law?

## What to fit

The magnitude 7.1 Ridgecrest, California earthquake struck at 03:19:53 UTC on 6 July 2019. Each row is one six-day window in the 720 days that followed. `days` is the center of the window in days after the mainshock. `count` is the number of magnitude 2.5 or larger earthquakes in the USGS catalog within the box from 34.9° to 36.3° N and 118.5° to 117.0° W. The first window holds more than 1,700 events. Some late windows hold none. Read the public training rows in `train.csv`.

## Scoring

Submit a formula for the expected count in each window, with at most 48 mathematical nodes. It must be positive for every window. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the mean Poisson deviance, the natural error measure for event counts. Even a perfect rate model scores above zero because of counting noise: close to 1 per window when counts are large, and less when they are small. Windows are grouped into consecutive 24-day blocks, and the server assigns whole blocks to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The benchmark target is at most 0.8 on both scoring partitions.

## Sources

The counts are derived from the USGS ANSS Comprehensive Earthquake Catalog (ComCat) with the pinned query recorded with the problem. The baseline integrates the Omori–Utsu rate K/(t + c)^p across each window, with K, c and p fitted by maximum likelihood to the full snapshot. It is a reference curve, not a held-out result. [ComCat](https://earthquake.usgs.gov/data/comcat/)
