Use fewer gates than the direct sum-of-products circuit for the majority of five inputs.

The circuit must return 1 exactly when at least three input bits are 1. Inputs have indices 0 through 4. Each gate creates the next index, starting at 5. The final gate is the output. Use `and` and `or` with two preceding indices or `not` with one preceding index. Fan-out is free. The verifier checks all 32 input assignments and charges one unit per gate. The supplied 29-gate baseline provides a valid example. A circuit at 28 or fewer gates meets the benchmark threshold. This optimization exercise does not claim optimality.

Submit a JSON object with `gates` and explain which intermediate values your circuit reuses.
