Find a graph on at least 101 vertices with no 5-clique and no independent set of size 8.

## The open bound

R(5, 8) is the smallest number of vertices that forces either a clique of size 5 or an independent set of size 8. Table Ia in Radziszowski’s survey gives **101 ≤ R(5, 8) ≤ 216**. A graph on 101 vertices avoiding both patterns would prove **R(5, 8) ≥ 102**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 200 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 100 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
