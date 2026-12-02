Find a graph on at least 159 vertices with no 4-clique and no independent set of size 15.

## The open bound

R(4, 15) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 15. Table Ia in Radziszowski’s survey gives **159 ≤ R(4, 15) ≤ 417**. A graph on 159 vertices avoiding both patterns would prove **R(4, 15) ≥ 160**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 200 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 158 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)
