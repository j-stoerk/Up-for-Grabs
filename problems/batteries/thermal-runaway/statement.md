When a lithium-ion cell fails, it can heat itself until its electrolyte burns and its electrodes decompose, and the heat spreads to its neighbours. Designers of battery packs for cars and spacecraft must know how much heat to contain. A common rule of thumb says a failing cell releases roughly its stored electrical energy as heat. But the chemistry, the state of charge and the cell's construction all shift that number. Can a formula predict the total heat released by cell designs it has never seen?

## What to fit

Each row is one fractional thermal runaway calorimetry test in the Battery Failure Databank by NREL and NASA, covering 18650, 21700 and D-format cells from many manufacturers, triggered by heaters, internal short-circuit devices or nails. Predict `heat`, the corrected total energy released in kJ, from `energy`, the cell's rated energy in Wh, `ocv`, its open-circuit voltage before the test, and `mass`, its mass in grams. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physical explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and measured heat, in dex. Every test of the same cell model stays in the same partition, and the server assigns cell models to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. The rule of thumb scores about 0.34 dex. The benchmark target is at most 0.1 dex on both scoring partitions.

## Sources

The Battery Failure Databank (revision 2, February 2024) is published by the National Renewable Energy Laboratory and NASA. Its terms require the NREL notice to accompany every copy. It is in `ufg/data/sources/thermal-runaway.NOTICE.txt`, and the databank's terms ask users to credit DOE/NREL/Alliance. `problems/prepare_more_seeds.py` reproduces the selection. [Battery Failure Databank](https://www.nlr.gov/transportation/battery-failure.html)
