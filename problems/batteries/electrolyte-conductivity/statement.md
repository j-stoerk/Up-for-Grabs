Almost every lithium-ion battery uses the same kind of electrolyte: lithium hexafluorophosphate dissolved in a blend of cyclic and linear carbonates. How fast ions move through it limits charging speed and cold-weather performance. Conductivity rises with salt concentration, peaks near one mole per kilogram and then falls as the solution grows viscous and ions pair up. It also depends strongly on temperature and on the solvent blend. Empirical fits such as the Casteel–Amis equation describe one blend at a time. Can one formula cover blends it has never seen?

## What to fit

Each row is one measurement from the CALiSol-23 compilation. We kept LiPF6 in mixtures of ethylene carbonate (EC), propylene carbonate (PC), dimethyl carbonate (DMC), ethyl methyl carbonate (EMC) and diethyl carbonate (DEC), with concentrations reported per kilogram of solvent and blends given by weight. Predict `k`, the ionic conductivity in mS/cm, from the molality `c`, the temperature `T` in kelvin and the five solvent weight fractions, which sum to one. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 80 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and measured conductivities, in dex. Every measurement of the same solvent blend stays in the same partition. The server assigns blends to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The benchmark target is at most 0.15 dex on both scoring partitions.

## Sources

CALiSol-23 by Paolo de Blasio, Jonas Elsborg, Tejs Vegge, Eibar Flores and Arghya Bhowmik (Technical University of Denmark), used under CC BY 4.0. We left out one source article whose values are about 80 times lower than every other article at the same conditions, which points to a unit inconsistency. The baseline is a least-squares fit to the full snapshot. `problems/prepare_more_seeds.py` reproduces the selection. [Dataset](https://doi.org/10.11583/DTU.24559960.v1)
