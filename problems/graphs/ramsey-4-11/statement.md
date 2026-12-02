Find a graph on at least 102 vertices with no 4-clique and no independent set of size 11.

## The open bound

R(4, 11) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 11. Table Ia in Radziszowski’s survey gives **102 ≤ R(4, 11) ≤ 191**. A graph on 102 vertices avoiding both patterns would prove **R(4, 11) ≥ 103**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 190 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 101 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
