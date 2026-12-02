Bigger mammals live longer: an elephant outlives a mouse many times over. The trend has famous exceptions, though. Bats, naked mole-rats and primates, humans included, live far longer than their size predicts. Can one expression in body mass predict the longevity of whole mammal families it has never seen?

## What to fit

Each row is one mammal species in AnAge with an adult body mass and a maximum recorded lifespan, keeping entries rated acceptable or high quality. Predict `years`, the maximum recorded lifespan, from `mass`, the adult body mass in grams. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log`, `abs`, `sin` or `cos`. Include a biological explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and observed lifespans, in dex. The server assigns entire taxonomic families to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions, so close relatives never straddle a split. The benchmark target is at most 0.17 dex on both scoring partitions.

## Sources

Data come from AnAge, the database of animal ageing and longevity in the Human Ageing Genomic Resources, used under CC BY 3.0. The baseline is the classic allometric form for mammals, with lifespan proportional to body mass to the power 0.20. [AnAge](https://genomics.senescence.info/species/) · [de Magalhães & Costa 2009](https://doi.org/10.1111/j.1420-9101.2009.01783.x)
