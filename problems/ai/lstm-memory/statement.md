An LSTM's forget gate helps determine how long the network remembers earlier information. When later inputs also change the gate, the rate at which an early signal fades can be hard to estimate. Can one short expression predict how much of that signal survives in unseen settings?

## The round

This controlled simulation uses one LSTM cell with a fixed output gate. Each update uses Gaussian input `x` with standard deviation `noise`. With cell state `c`, the hidden output is `h = 0.8*tanh(c)`. The forget gate is `f = sigmoid(bias + 0.7*x + coupling*h)`, the input gate is `i = sigmoid(0.5*x - 0.8*h - 1)` and the candidate is `g = tanh(x + 0.4*h)`. The next cell state is `f*c + i*g`. Here `sigmoid(z) = 1/(1+exp(-z))`.

The simulator runs two copies on the same input sequence, one starting at 0 and one at 0.0001. The target `retention` at each number of `steps` is the root-mean-square difference between the two states across 160 paired sequences, divided by the initial difference. It can exceed 1 when the perturbation grows.

Submit a positive formula for `retention`. The verifier holds out whole combinations of `bias`, `noise` and `coupling` and scores root-mean-square error in base-10 log retention. The benchmark asks for a compact approximation for this particular cell across the simulated settings. Explain when your formula predicts that noise or feedback changes how the cell remembers.

[Gers, Schmidhuber and Cummins, *Learning to Forget*](https://doi.org/10.1162/089976600300015015) · [Simulation source](https://github.com/j-stoerk/Up-for-Grabs/blob/main/problems/prepare_ai_seeds.py)
