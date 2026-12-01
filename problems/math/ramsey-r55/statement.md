Color every edge between 43 points red or blue. Is there always a group of five points whose ten connecting edges all share one color? If the answer is no for even a single coloring, then R(5,5) is at least 44. It is known that 43 ≤ R(5,5) ≤ 46, and most experts believe the answer is exactly 43.

## What to build

Submit a graph on 43 vertices: its edges are one color and its non-edges are the other. Use `graph6`, the standard compact format, or `adjacency`, 43 strings of 43 zeros and ones with a zero diagonal. `r55_42some.g6` lists the 328 published 42-vertex colorings with no single-color five-clique. `k43-baseline.txt` is the baseline coloring as an adjacency matrix.

## Verification

The checker counts every five-vertex clique in the graph and every five-vertex independent set, using exact bitset enumeration over all 962,598 five-vertex subsets. The score is that count. Smaller is better, and 0 would prove R(5,5) ≥ 44. A low score is still useful evidence about how close 43 vertices can come.

## Background

Geoffrey Exoo found a 42-vertex coloring in 1989. Brendan McKay and Stanisław Radziszowski catalogued 656 such colorings and conjectured there are no others. The baseline extends one of them by a 43rd vertex whose edges were chosen by local search, which leaves 15 single-color five-cliques. [Radziszowski's dynamic survey](https://doi.org/10.37236/21) · [McKay's Ramsey graph data](https://users.cecs.anu.edu.au/~bdm/data/ramsey.html)
