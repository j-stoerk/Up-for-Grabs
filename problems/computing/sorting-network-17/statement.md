A sorting network is a fixed sequence of compare-and-swap steps that sorts every possible input, the same way every time. Nobody knows the fewest steps needed for 17 inputs. The best known network uses 71. Can you sort 17 inputs with 70?

## What to build

Submit a list of comparators `[i, j]` with `0 <= i < j < 17`. Each comparator looks at wires `i` and `j` and leaves the smaller value on `i` and the larger value on `j`. They apply in the order given, and comparators on disjoint wires may share a layer. `record-71.json` contains the published 71-comparator network for reference.

## Verification

By the zero-one principle, a network sorts every input if and only if it sorts all 2¹⁷ = 131,072 vectors of zeros and ones. The checker runs all of them at once with bitwise operations and accepts the network only if every output is in ascending order. The score is the number of comparators. Smaller is better. A valid network with at most 70 comparators sets a new record.

## Background

Minimum sizes are proven only up to 12 inputs, where the answer is 39 comparators. For 13 to 16 inputs the best known networks date back decades. The 71-comparator network for 17 inputs is due to Vinod Valsalam and Risto Miikkulainen. Bert Dobbelaere's version reduces its depth to 12 layers. [Valsalam & Miikkulainen 2013](https://jmlr.org/papers/v14/valsalam13a.html) · [Smallest and fastest known networks](https://bertdobbelaere.github.io/sorting_networks_extended.html)
