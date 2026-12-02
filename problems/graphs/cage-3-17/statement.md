Construct a connected 3-regular graph of girth 17 on fewer than 2048 vertices.

## The open bound

The (3, 17) cage problem asks for the smallest simple graph in which every vertex has 3 neighbors and the shortest cycle has length 17. The cited bounds put the minimum between **768 and 2048** vertices. House of Graphs provides the 2048-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly 17. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds](https://houseofgraphs.org/meta-directory/cages) · [Baseline graph file](https://houseofgraphs.org/data/cages/k3_g17_n2048.g6) · [Lower-bound survey, Table 2](https://arxiv.org/html/2511.07247v3#S4.T2)
