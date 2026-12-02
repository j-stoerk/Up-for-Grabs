In English the most common word, "the", makes up about one word in fourteen; the second makes up half as many, the third a third as many. George Kingsley Zipf made this rank–frequency rule famous, and Benoît Mandelbrot refined it with a shift and an exponent. The law bends at the top ranks and in the long tail, and it changes with the length of the text. Can one formula in rank and book length predict word frequencies in books it has never seen?

## What to fit

Each row is one rank in one book's word-frequency table: `share` is the fraction of all words in the book taken by its `rank`-th most common word, and `tokens` is the book's length in words. Ranks are sampled roughly evenly on a log scale from 1 to 3,000. The 45 books are public-domain classics from Project Gutenberg. Read the public training rows in `train.csv`.

## Scoring

Submit a positive formula with at most 48 mathematical nodes. Use arithmetic, powers, and single-argument `sqrt`, `exp`, `log` (natural), `abs`, `sin` or `cos`. Include a linguistic explanation with your submission.

The score is the root mean square of the differences between the base-ten logs of predicted and counted shares, in dex. Every rank of a book stays in the same partition. The server assigns these groups to training, public-scoring and private-scoring partitions in approximately 60/20/20 proportions. Zipf's classic 0.1/rank scores about 0.13 dex on the full snapshot. The benchmark target is at most 0.04 dex on both scoring partitions.

## Sources

The texts are public-domain ebooks from Project Gutenberg's official mirror; `problems/prepare_more_seeds.py` lists them and reproduces the counts. [Project Gutenberg](https://www.gutenberg.org/)
