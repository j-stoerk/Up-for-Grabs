Construct a connected 3-regular graph of girth 18 on fewer than 2560 vertices.

## The open bound

The (3, 18) cage problem asks for the smallest simple graph in which every vertex has 3 neighbors and the shortest cycle has length 18. The cited bounds put the minimum between **1024 and 2560** vertices. House of Graphs provides the 2560-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly 18. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds](https://houseofgraphs.org/meta-directory/cages) · [Baseline graph file](https://houseofgraphs.org/data/cages/k3_g18_n2560.g6) · [Lower-bound survey, Table 2](https://arxiv.org/html/2511.07247v3#S4.T2)
