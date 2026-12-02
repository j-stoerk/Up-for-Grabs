Find a graph on at least 49 vertices with no 4-clique and no independent set of size 7.

## The open bound

R(4, 7) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 7. Table Ia in Radziszowski’s survey gives **49 ≤ R(4, 7) ≤ 61**. A graph on 49 vertices avoiding both patterns would prove **R(4, 7) ≥ 50**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 60 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 48 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
