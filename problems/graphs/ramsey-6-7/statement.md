Find a graph on at least 115 vertices with no 6-clique and no independent set of size 7.

## The open bound

R(6, 7) is the smallest number of vertices that forces either a clique of size 6 or an independent set of size 7. Table Ia in Radziszowski’s survey gives **115 ≤ R(6, 7) ≤ 298**. A graph on 115 vertices avoiding both patterns would prove **R(6, 7) ≥ 116**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 200 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 114 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
