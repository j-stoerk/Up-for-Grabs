The QT interval on an ECG spans the electrical activation and recovery of the heart's ventricles. A long QT warns of dangerous arrhythmias, and every new drug must be checked for prolonging it. But QT shortens as the heart beats faster, so clinicians correct it for heart rate. Bazett's 1920 square-root formula is still the default, even though it over-corrects at high heart rates. Fridericia's cube root and dozens of later formulas have not settled the question. What is the right correction?

## What to fit

Each row is one 10-second, 12-lead ECG from PTB-XL that cardiologists labelled as normal with sinus rhythm. Predict `qt`, the global QT interval in milliseconds, from `rr`, the mean RR interval in milliseconds (60,000 divided by the heart rate), `age` in years and `female` (1 for women, 0 for men). The intervals are the GE Marquette 12SL measurements published in PTB-XL+. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 64 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a physiological explanation with your submission.

The score is the root mean square error in milliseconds. All ECGs of a patient stay in the same partition, and the server assigns patients to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Fridericia's correction scores about 18 ms on the full snapshot and Bazett's about 21 ms. The benchmark target is at most 16 ms on both scoring partitions.

## Sources

PTB-XL by Patrick Wagner, Nils Strodthoff and colleagues at the Physikalisch-Technische Bundesanstalt and the Fraunhofer Heinrich Hertz Institute, with the PTB-XL+ feature tables, both on PhysioNet under CC BY 4.0. The baselines' reference QTc values are least-squares fits to the full snapshot. `problems/prepare_more_seeds.py` reproduces the selection. [PTB-XL](https://doi.org/10.1038/s41597-020-0495-6) · [PTB-XL+](https://doi.org/10.1038/s41597-023-02153-8)
