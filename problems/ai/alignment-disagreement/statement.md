Human feedback helps align language models with what people want. Two reviewers may pick different answers or agree on the winner and differ on how much better it is. Could a short formula flag comparisons that would benefit from another review?

## The round

The round uses English general-domain examples from NVIDIA's HelpSteer3-Preference release with three individual ratings for each answer pair. Each rating records the preferred answer and the strength of the preference. The target `disagreement` is the fraction of the three rater pairs with different scores. If two people give the same rating and the third gives a different one, the target is 2/3.

`first_strength` is the absolute score of the first annotation in the released record. `context_words` and `turns` count words and messages in the preceding conversation. `response_words` is the total word count of the two answers. `imbalance` is their absolute length difference divided by their total length. `overlap` is the size of the intersection of their lowercase word sets divided by the size of the union.

Submit a compact formula that returns a fraction between 0 and 1. Comparisons from the same conversation stay together. The verifier scores root-mean-square error on held-out conversations. The score measures how well your formula predicts disagreement in this collection of ratings. Explain what happens when the answers share more words or the initial rating expresses a stronger preference.

[Wang et al., HelpSteer3-Preference](https://arxiv.org/abs/2505.11475) · [NVIDIA data release](https://huggingface.co/datasets/nvidia/HelpSteer3) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
