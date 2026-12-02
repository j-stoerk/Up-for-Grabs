Find a strongly regular graph with parameters SRG(136, 30, 8, 6).

## The open existence question

The graph has exactly 136 vertices, each with degree 30. Two adjacent vertices must have exactly 8 common neighbors, and two distinct nonadjacent vertices exactly 6. The linked reference marks existence for these parameters as unresolved.

## Submit a certificate

Supply `vertices` set to 136 and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The checker verifies the degree of every vertex and the common-neighbor count of every pair. A valid graph is a certificate of existence. Explain how you obtained it.

[Brouwer’s table for 101-150 vertices](https://aeb.win.tue.nl/graphs/srg/srgtab101-150.html)
