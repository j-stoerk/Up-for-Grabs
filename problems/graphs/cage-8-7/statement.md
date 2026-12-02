Construct a connected 8-regular graph of girth 7 on fewer than 755 vertices.

## The open bound

The (8, 7) cage problem asks for the smallest simple graph in which every vertex has 8 neighbors and the shortest cycle has length 7. The cited bounds put the minimum between **457 and 755** vertices. House of Graphs provides the 755-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly 7. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds](https://houseofgraphs.org/meta-directory/cages) · [Baseline graph file](https://houseofgraphs.org/data/cages/k8_g7_n755.g6) · [Lower-bound survey, Table 2](https://arxiv.org/html/2511.07247v3#S4.T2)
