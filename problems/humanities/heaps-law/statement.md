Read a novel and count the different words you meet. New words keep appearing, but ever more slowly: Harold Heaps described the vocabulary as growing like a power of the text length, with an exponent around one half. Authors differ, though. Dense philosophy, children's books and translated epics climb at different rates, and real curves bend away from a pure power law. Can one formula predict the vocabulary of books it has never seen?

## What to fit

Each row is a point on one book's vocabulary curve: after `tokens` words of the text, `vocabulary` distinct word forms have appeared. Words are lower-cased letter sequences (with internal apostrophes), and the Project Gutenberg header and licence are removed. The 45 books are well-known public-domain classics, from Homer and Plato in translation to Fitzgerald. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a linguistic explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and counted vocabularies, in dex. Every point of a book stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. A single Heaps power law scores about 0.08 dex on the full snapshot. The benchmark target is at most 0.035 dex on both scoring partitions.

## Sources

The texts are public-domain ebooks from Project Gutenberg, downloaded from its official mirror; the list of ebook numbers is in `problems/prepare_more_seeds.py`, which reproduces the counts. The baseline is a least-squares fit to the full snapshot. [Project Gutenberg](https://www.gutenberg.org/) · [Heaps 1978](https://doi.org/10.1016/0306-4573(78)90010-7)
