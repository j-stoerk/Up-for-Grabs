Find a graph on at least 73 vertices with no 4-clique and no independent set of size 9.

## The open bound

R(4, 9) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 9. Table Ia in Radziszowski’s survey gives **73 ≤ R(4, 9) ≤ 115**. A graph on 73 vertices avoiding both patterns would prove **R(4, 9) ≥ 74**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 114 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 72 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
