Find a graph on at least 92 vertices with no 4-clique and no independent set of size 10.

## The open bound

R(4, 10) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 10. Table Ia in Radziszowski’s survey gives **92 ≤ R(4, 10) ≤ 149**. A graph on 92 vertices avoiding both patterns would prove **R(4, 10) ≥ 93**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 148 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 91 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
