Construct a connected 3-regular graph of girth 14 on fewer than 372 vertices.

## The open bound

The (3, 14) cage problem asks for the smallest simple graph in which every vertex has 3 neighbors and the shortest cycle has length 14. The cited bounds put the minimum between **258 and 372** vertices. House of Graphs provides the 372-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly 14. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds](https://houseofgraphs.org/meta-directory/cages) · [Baseline graph file](https://houseofgraphs.org/data/cages/k3_g14_n372.g6) · [Lower-bound survey, Table 2](https://arxiv.org/html/2511.07247v3#S4.T2)
