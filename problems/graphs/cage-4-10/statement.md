Construct a connected 4-regular graph of girth 10 on fewer than 320 vertices.

## The open bound

The (4, 10) cage problem asks for the smallest simple graph in which every vertex has 4 neighbors and the shortest cycle has length 10. The cited bounds put the minimum between **243 and 320** vertices. House of Graphs provides the 320-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly 10. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds](https://houseofgraphs.org/meta-directory/cages) · [Baseline graph file](https://houseofgraphs.org/data/cages/k4_g10_n320.g6) · [Lower-bound survey, Table 2](https://arxiv.org/html/2511.07247v3#S4.T2)
