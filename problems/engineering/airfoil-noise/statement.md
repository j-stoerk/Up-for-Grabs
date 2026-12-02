Wind turbines, fans and aircraft wings all hum, and much of that sound comes from air rushing past the trailing edge of the blade. NASA measured it in an anechoic wind tunnel in the 1980s, and the semi-empirical Brooks–Pope–Marcolini model still underpins wind-turbine noise prediction. Can a compact formula predict the noise spectrum for blade configurations it has never seen?

## What to fit

Each row is one third-octave band of one wind-tunnel test on a NACA 0012 airfoil section. Predict `spl`, the scaled sound pressure level in dB, from the band's `frequency` in Hz, the `angle` of attack in degrees, the `chord` length in metres, the free-stream `velocity` in m/s and the suction-side displacement `thickness` in metres. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square error in dB. Every band of a test configuration (chord, speed and angle) stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A log-linear trend scores about 5.1 dB on the full snapshot. The benchmark target is at most 2.5 dB on both scoring partitions.

## Sources

The airfoil self-noise dataset from NASA Langley, by Thomas Brooks, Stuart Pope and Michael Marcolini, in the UCI Machine Learning Repository under CC BY 4.0. The baseline is a least-squares fit to the full snapshot. [UCI dataset](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise) · [NASA RP-1218](https://ntrs.nasa.gov/citations/19890016302)
