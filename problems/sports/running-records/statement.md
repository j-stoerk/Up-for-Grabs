Double the distance of a race and the record time grows by a bit more than double. In 1906 Arthur Kennelly noticed that world records fall close to a single power law, and in 1981 Peter Riegel gave runners the rule that time grows as distance to the power 1.06. Sprints break the rule because runners must first accelerate, and the longest races bend it as fuel runs low. Can one formula capture every distance from 100 metres to the marathon?

## What to fit

Each row is one current senior world record on the track or the road: 100 m, 200 m, 400 m, 800 m, 1000 m, 1500 m, the mile, 2000 m, 3000 m, 5000 m, 10,000 m, the half marathon and the marathon, for men and for women. Predict `time` in seconds from `distance` in metres and `female`. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physiological explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and record times, in dex. The men's and women's records for a distance stay in the same partition, and the server assigns distances to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Riegel's law scores about 0.044 dex on the full snapshot. Because a single power law already fits the middle distances well, the benchmark target is strict: at most 0.003 dex, under 1%, on both scoring partitions.

## Sources

The records were read from Wikipedia's list of world records in athletics on 2 December 2026, under CC BY-SA 4.0, so this derived table carries the same licence. World Athletics ratifies the records. The baseline's coefficient and the women's factor are least-squares fits to the races of 800 m and longer. `problems/prepare_more_seeds.py` reproduces the table. [Wikipedia](https://en.wikipedia.org/wiki/List_of_world_records_in_athletics) · [World Athletics](https://worldathletics.org/records/by-category/world-records)
