Find a graph on at least 47 vertices with no 3-clique and no independent set of size 11.

## The open bound

R(3, 11) is the smallest number of vertices that forces either a clique of size 3 or an independent set of size 11. Table Ia in Radziszowski’s survey gives **47 ≤ R(3, 11) ≤ 50**. A graph on 47 vertices avoiding both patterns would prove **R(3, 11) ≥ 48**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 49 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 46 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
