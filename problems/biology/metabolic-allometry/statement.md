A mammal ten thousand times heavier than another burns only about a thousand times as much energy at rest. Max Kleiber reported in 1932 that resting metabolic rate scales as body mass to the power ¾, not the ⅔ that heat loss through the skin would suggest. Why the exponent is ¾, and whether a single exponent fits small and large mammals alike, is still debated. Can a formula in body mass beat Kleiber's law on mammal families it has never seen?

## What to fit

Each row is one mammal species in AnAge with a resting metabolic rate and the body mass at which it was measured, keeping entries rated acceptable or high quality. Predict `power`, the metabolic rate in watts, from `mass` in grams. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include a physiological explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and observed rates, in dex. The server assigns entire taxonomic families to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Kleiber's law scores about 0.19 dex on the full snapshot. The benchmark target is at most 0.15 dex on both scoring partitions.

## Sources

Data come from AnAge, the database of animal ageing and longevity in the Human Ageing Genomic Resources, used under CC BY 3.0. The baseline is Kleiber's 70 kcal per day per kilogram to the ¾, converted to watts and grams. The dashed curve is the ⅔ surface law, matched to Kleiber's law at one kilogram. [AnAge](https://genomics.senescence.info/species/) · [Kleiber 1932](https://doi.org/10.3733/hilg.v06n11p315)
