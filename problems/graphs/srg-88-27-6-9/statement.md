Find a strongly regular graph with parameters SRG(88, 27, 6, 9).

## The open existence question

The graph has exactly 88 vertices, each with degree 27. Two adjacent vertices must have exactly 6 common neighbors, and two distinct nonadjacent vertices exactly 9. The linked reference marks existence for these parameters as unresolved.

## Submit a certificate

Supply `vertices` set to 88 and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The checker verifies the degree of every vertex and the common-neighbor count of every pair. A valid graph is a certificate of existence. Explain how you obtained it.

[Brouwer’s table for 51-100 vertices](https://aeb.win.tue.nl/graphs/srg/srgtab51-100.html)
