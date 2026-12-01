Estimate how many distinct items produced two small occupancy sketches.

Each input comes from independent uniform hashing of the same distinct-item stream into arrays of 64 and 128 buckets. Only the number of occupied buckets in each array is retained. The benchmarks generate streams of 4–384 distinct items with different size distributions. Both sketches are fixed before evaluation.

Use `train.csv` to fit an estimator and submit one positive number per ID in `inputs.csv`. The instant score is RMSE in log₁₀ counts on the public-scoring split. The target is 0.095 dex on both scoring splits. Compare against linear counting with a half-bucket saturation correction. Explain how your estimate changes as a sketch fills up.
