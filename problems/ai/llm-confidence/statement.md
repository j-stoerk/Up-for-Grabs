A language model can give a wrong answer with high confidence. Better calibration could help a system decide when to ask for a human check. Can a short rule translate a model's reported probabilities into a better estimate of whether its answer is right on subjects absent from training?

## The round

The public release records probabilities assigned to four answer options on multiple-choice MMLU questions. This round uses seven models, 17 subjects and a reproducible sample of questions. For each attempt, `confidence` is the highest probability after normalizing over the four options. `margin` is the gap between the top two normalized probabilities. `support` is the total probability the model assigned to the four options before normalization. `reasoning` indicates whether the probabilities were recorded after the model produced its reasoning. The target `correct` is 1 when the highest-probability option matches the answer key and 0 otherwise.

Submit a compact formula that estimates a probability between 0 and 1. The verifier keeps each subject together, including all attempts at the same question. The score is the square root of the Brier score, which is root-mean-square error on these binary outcomes. The round tests calibration for four-option questions on this collection of models. Explain which inputs tell you when to rely less on the top-choice probability.

[Fu et al., data release](https://doi.org/10.5281/zenodo.18610844) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
