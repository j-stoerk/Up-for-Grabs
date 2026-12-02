Find a graph on at least 36 vertices with no 4-clique and no independent set of size 6.

## The open bound

R(4, 6) is the smallest number of vertices that forces either a clique of size 4 or an independent set of size 6. Table Ia in Radziszowski’s survey gives **36 ≤ R(4, 6) ≤ 41**. A graph on 36 vertices avoiding both patterns would prove **R(4, 6) ≥ 37**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to 40 vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses 35 vertices.

[Small Ramsey Numbers, revision 18, Table Ia](https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6)

[Published baseline graphs in graph6 format](https://users.cecs.anu.edu.au/~bdm/data/r46_35some.g6)
