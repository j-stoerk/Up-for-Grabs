Find a graph on at least 59 vertices with no 5-clique and no independent set of size 6.

## The open bound

R(5, 6) is the smallest number of vertices that forces either a clique of size 5 or an independent set of size 6. Table Ia in Radziszowski’s survey gives **59 ≤ R(5, 6) ≤ 87**. A graph on 59 vertices avoiding both patterns would prove **R(5, 6) ≥ 60**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 86 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 58 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
