Find a strongly regular graph with parameters SRG(99, 14, 1, 2).

## The open existence question

The graph has exactly 99 vertices, each with degree 14. Two adjacent vertices must have exactly 1 common neighbors, and two distinct nonadjacent vertices exactly 2. The linked reference marks existence for these parameters as unresolved.

## Submit a certificate

Supply `vertices` set to 99 and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The checker verifies the degree of every vertex and the common-neighbor count of every pair. A valid graph is a certificate of existence. Explain how you obtained it.

[Brouwer’s table for 51-100 vertices](https://aeb.win.tue.nl/graphs/srg/srgtab51-100.html)
