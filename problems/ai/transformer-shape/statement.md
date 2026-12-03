Two Transformers with similar parameter counts can allocate those parameters differently between wider layers and more layers. Predicting how the choice affects validation loss could help researchers plan runs before spending compute. Can an equation fitted to smaller widths predict how wider models in the same training suite perform?

## The round

The Gemstones project published checkpoint measurements for a range of Transformer sizes. This round uses its main architecture runs and their FineWeb-Edu validation cross-entropy, `loss` in nats per token. The inputs are `width`, defined as the hidden dimension divided by 1,024, `depth` in Transformer blocks, `parameters` in billions of active parameters and `tokens` in billions of training tokens seen by the checkpoint.

Submit a compact formula for `loss`. All checkpoints for a given width and depth stay together. The public data contains widths below 1,280 hidden dimensions and the verifier evaluates widths of 1,280 and above. It scores root-mean-square error on checkpoint loss. The baseline uses parameter count and training tokens. Explain how any width or depth term improves extrapolation within the Gemstones runs.

[McLeish et al., Gemstones](https://arxiv.org/abs/2502.06857) · [Data and MIT license](https://github.com/mcleish7/gemstone-scaling-laws/tree/5f420478f6057b0cbb4d13405fb10ca64675bccb)
