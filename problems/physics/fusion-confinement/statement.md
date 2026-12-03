A tokamak has to keep energy in a hot plasma long enough for fusion to be useful. Experiments on present-day machines reveal scaling patterns, but different tokamaks cover different sizes, shapes and operating conditions. Can one short formula predict energy confinement time on a machine it has never seen?

## The round

The data use the standard-selection flag from the International Tokamak Physics Activity H-mode confinement database, version DB5.2.3. The target is the measured thermal energy confinement time `confinement` in seconds. Inputs are the magnitude of the plasma `current` (MA), toroidal magnetic `field` (T), line-averaged electron `density` (in units of 10¹⁹ m⁻³), thermal `power` loss (MW), major `radius` (m), plasma `elongation`, inverse aspect ratio `aspect` (minor radius divided by major radius), effective ion `mass` (atomic mass units), and plasma triangularity `delta`.

Submit a formula that returns a positive time in seconds. All measurements from a given tokamak belong to one partition. The score is root-mean-square error in log₁₀ seconds. The published ITPA20 engineering scaling provides a reference. This round assesses generalization across existing machines.

[ITPA data and variable definitions](https://osf.io/drwcq/) · [Verdoolaege et al., ITPA20 engineering scaling in equation 7](https://doi.org/10.1088/1741-4326/abdb91)
