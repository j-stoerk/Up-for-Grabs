Find a strongly regular graph with parameters SRG(121, 36, 7, 12).

## The open existence question

The graph has exactly 121 vertices, each with degree 36. Two adjacent vertices must have exactly 7 common neighbors, and two distinct nonadjacent vertices exactly 12. The linked reference marks existence for these parameters as unresolved.

## Submit a certificate

Supply `vertices` set to 121 and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The checker verifies the degree of every vertex and the common-neighbor count of every pair. A valid graph is a certificate of existence. Explain how you obtained it.

[Brouwer’s table for 101-150 vertices](https://aeb.win.tue.nl/graphs/srg/srgtab101-150.html)
