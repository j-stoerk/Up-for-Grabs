Find a graph on at least 53 vertices with no 3-clique and no independent set of size 12.

## The open bound

R(3, 12) is the smallest number of vertices that forces either a clique of size 3 or an independent set of size 12. Table Ia in Radziszowski’s survey gives **53 ≤ R(3, 12) ≤ 59**. A graph on 53 vertices avoiding both patterns would prove **R(3, 12) ≥ 54**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 58 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 52 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
