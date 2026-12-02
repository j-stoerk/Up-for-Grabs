"""Exact certificate checkers for open combinatorial problems."""

from collections import deque


def constant_weight(answer, *, length, distance, weight, upper):
    words = answer.get("words") if isinstance(answer, dict) else None
    if not isinstance(words, list) or not 1 <= len(words) <= upper:
        raise ValueError(f"Supply between 1 and {upper} binary words.")
    packed = []
    for word in words:
        if not isinstance(word, str) or len(word) != length or set(word) - {"0", "1"}:
            raise ValueError(f"Each word must be a binary string of length {length}.")
        mask = int(word, 2)
        if mask.bit_count() != weight:
            raise ValueError(f"Each word must have exactly {weight} ones.")
        packed.append(mask)
    for i, word in enumerate(packed):
        if any((word ^ packed[j]).bit_count() < distance for j in range(i)):
            raise ValueError(f"Two words differ in fewer than {distance} positions.")
    return 1 / len(packed)


def _graph(answer, *, minimum, maximum):
    if not isinstance(answer, dict):
        raise ValueError("Supply vertices and edges.")
    vertices, edges = answer.get("vertices"), answer.get("edges")
    if type(vertices) is not int or not minimum <= vertices <= maximum:
        raise ValueError(f"Supply a graph with {minimum} to {maximum} vertices.")
    if not isinstance(edges, list) or len(edges) > min(vertices * (vertices - 1) // 2, 100_000):
        raise ValueError("Invalid edge list length.")
    neighbors = [0] * vertices
    for edge in edges:
        if (not isinstance(edge, list) or len(edge) != 2 or any(type(i) is not int for i in edge)
                or not 0 <= edge[0] < edge[1] < vertices):
            raise ValueError(f"Each edge must be [u, v] with 0 <= u < v < {vertices}.")
        u, v = edge
        if neighbors[u] & (1 << v):
            raise ValueError("Duplicate edge.")
        neighbors[u] |= 1 << v
        neighbors[v] |= 1 << u
    return neighbors


def _vertices(mask):
    while mask:
        vertex = mask.bit_length() - 1
        yield vertex
        mask ^= 1 << vertex


def _has_clique(neighbors, size):
    """Decide clique existence, pruning with a proper coloring of each candidate set."""
    visited = 0

    def search(candidates, needed):
        nonlocal visited
        if candidates.bit_count() < needed:
            return False
        if needed == 1:
            return True
        visited += 1
        if visited > 100_000:
            raise ValueError("Clique search reached its verification limit. This graph has no verdict.")
        uncolored = candidates
        ordered = []
        color = 0
        while uncolored:
            color += 1
            same_color = uncolored
            while same_color:
                vertex = same_color.bit_length() - 1
                bit = 1 << vertex
                uncolored ^= bit
                same_color &= ~(bit | neighbors[vertex])
                ordered.append((vertex, color))
        for vertex, bound in reversed(ordered):
            if bound < needed:
                return False
            if search(candidates & neighbors[vertex], needed - 1):
                return True
            candidates ^= 1 << vertex
        return False

    return search((1 << len(neighbors)) - 1, size)


def ramsey_lower(answer, *, clique, independent, maximum):
    graph = _graph(answer, minimum=1, maximum=maximum)
    if _has_clique(graph, clique):
        raise ValueError(f"The graph contains a clique of size {clique}.")
    full = (1 << len(graph)) - 1
    complement = [full ^ row ^ (1 << i) for i, row in enumerate(graph)]
    if _has_clique(complement, independent):
        raise ValueError(f"The graph contains an independent set of size {independent}.")
    return 1 / len(graph)


def cage(answer, *, degree, girth, upper):
    graph = _graph(answer, minimum=degree + 1, maximum=upper)
    if any(row.bit_count() != degree for row in graph):
        raise ValueError(f"Every vertex must have degree {degree}.")
    neighbors = [tuple(_vertices(row)) for row in graph]
    size = len(neighbors)
    seen = {0}
    pending = deque([0])
    while pending:
        for vertex in neighbors[pending.popleft()]:
            if vertex not in seen:
                seen.add(vertex)
                pending.append(vertex)
    if len(seen) != size:
        raise ValueError("The graph must be connected.")

    attained = False
    for root in range(size):
        depth = [-1] * size
        parent = [-1] * size
        depth[root] = 0
        pending.append(root)
        while pending:
            vertex = pending.popleft()
            if depth[vertex] > girth // 2:
                break
            for other in neighbors[vertex]:
                if depth[other] == -1:
                    depth[other] = depth[vertex] + 1
                    parent[other] = vertex
                    pending.append(other)
                elif other != parent[vertex]:
                    length = depth[vertex] + depth[other] + 1
                    if length < girth:
                        raise ValueError(f"The graph contains a cycle shorter than {girth}.")
                    attained |= length == girth
        pending.clear()
    if not attained:
        raise ValueError(f"The graph has no cycle of length {girth}.")
    return size


def strongly_regular(answer, *, vertices, degree, adjacent, nonadjacent):
    graph = _graph(answer, minimum=vertices, maximum=vertices)
    if any(row.bit_count() != degree for row in graph):
        raise ValueError(f"Every vertex must have degree {degree}.")
    for i, row in enumerate(graph):
        for j in range(i):
            target = adjacent if row & (1 << j) else nonadjacent
            if (row & graph[j]).bit_count() != target:
                raise ValueError("A vertex pair has the wrong number of common neighbors.")
    return 0


RESEARCH_CHECKERS = {
    "constant_weight": (constant_weight, ["fixed word length and weight", "all pairwise Hamming distances"]),
    "ramsey_lower": (ramsey_lower, ["simple graph", "clique and independent-set exclusions"]),
    "cage": (cage, ["simple connected regular graph", "exact girth"]),
    "strongly_regular": (strongly_regular, ["fixed vertex count and degree", "exact common-neighbor counts"]),
}
