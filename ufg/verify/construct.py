"""Deterministic exact certificate checkers."""

from itertools import combinations, product


def kissing(answer, dimension):
    """Check equal lengths and pairwise separation exactly."""
    vectors = answer.get("vectors") if isinstance(answer, dict) else None
    if not isinstance(vectors, list) or not 1 <= len(vectors) <= 128:
        raise ValueError("Supply between 1 and 128 vectors.")
    for row in vectors:
        if (not isinstance(row, list) or len(row) != dimension
                or any(type(x) is not int or abs(x) > 10**12 for x in row)):
            raise ValueError(f"Each vector must have {dimension} bounded integer coordinates.")
    norm = sum(x*x for x in vectors[0])
    if not norm or any(sum(x*x for x in row) != norm for row in vectors):
        raise ValueError("All vectors must have the same nonzero squared norm.")
    if any(2 * sum(a*b for a, b in zip(left, right, strict=True)) > norm
           for left, right in combinations(vectors, 2)):
        raise ValueError("At least two spheres overlap.")
    return 1 / len(vectors)


def majority_circuit(answer, inputs):
    """Use one bit per truth assignment and evaluate gates as parallel bitsets."""
    gates = answer.get("gates") if isinstance(answer, dict) else None
    if not isinstance(gates, list) or not 1 <= len(gates) <= 256:
        raise ValueError("Supply between 1 and 256 gates.")
    cases = range(2**inputs)
    mask = (1 << len(cases)) - 1
    bits = [sum(1 << case for case in cases if case & (1 << i)) for i in range(inputs)]
    for gate in gates:
        if not isinstance(gate, list) or not gate or gate[0] not in ("and", "or", "not"):
            raise ValueError("Use and, or, or not gates.")
        operation, *sources = gate
        if (len(sources) != (1 if operation == "not" else 2)
                or any(type(i) is not int or not 0 <= i < len(bits) for i in sources)):
            raise ValueError("Gate inputs must reference preceding indices.")
        first = bits[sources[0]]
        if operation == "not":
            bits.append(first ^ mask)
        elif operation == "and":
            bits.append(first & bits[sources[1]])
        else:
            bits.append(first | bits[sources[1]])
    if bits[-1] != sum(1 << case for case in cases if case.bit_count() > inputs // 2):
        raise ValueError("The circuit fails the majority truth table.")
    return len(gates)


def hadamard(answer, order):
    rows = answer.get("matrix") if isinstance(answer, dict) else None
    if not isinstance(rows, list) or len(rows) != order:
        raise ValueError(f"Supply a matrix with {order} rows.")
    packed = []
    for row in rows:
        if isinstance(row, list) and len(row) == order:
            if any(type(x) is not int or x not in (-1, 1) for x in row):
                raise ValueError("Entries must be +1 or -1.")
            row = "".join("+" if x == 1 else "-" for x in row)
        if not isinstance(row, str) or len(row) != order or set(row) - {"+", "-"}:
            raise ValueError(f"Each row must contain {order} signs.")
        packed.append(int(row.translate(str.maketrans("+-", "10")), 2))
    # For sign rows dot(a,b) = n - 2*Hamming(a,b). Python integers are exact.
    for i, a in enumerate(packed):
        for j in range(i):
            if 2 * (a ^ packed[j]).bit_count() != order:
                raise ValueError("Certificate contains nonorthogonal rows.")
    return 0


def sorting_network(answer, inputs):
    """Count comparators after proving the network sorts all 2**inputs zero-one vectors."""
    pairs = answer.get("comparators") if isinstance(answer, dict) else None
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= 1000 or not 2 <= inputs <= 20:
        raise ValueError("Supply a list of comparators.")
    for pair in pairs:
        if (not isinstance(pair, list) or len(pair) != 2 or any(type(v) is not int for v in pair)
                or not 0 <= pair[0] < pair[1] < inputs):
            raise ValueError(f"Each comparator is [i, j] with 0 <= i < j < {inputs}.")
    # Zero-one principle, bit-parallel: bit x of wire k is bit k of input vector x.
    # A comparator sends the minimum (AND) to the lower wire and the maximum (OR) to the upper wire.
    size = 1 << inputs
    ones = (1 << size) - 1
    wires = []
    for k in range(inputs):
        block = 1 << (k + 1)
        unit = ((1 << (1 << k)) - 1) << (1 << k)
        wires.append(unit * (ones // ((1 << block) - 1)))
    for i, j in pairs:
        wires[i], wires[j] = wires[i] & wires[j], wires[i] | wires[j]
    # Ascending output: wherever wire k carries a one, wire k+1 must too.
    if any(wires[k] & ~wires[k + 1] for k in range(inputs - 1)):
        raise ValueError("The network leaves some input unsorted.")
    return len(pairs)


def _graph6(text):
    if not isinstance(text, str) or not text or not all(63 <= ord(c) <= 126 for c in text):
        raise ValueError("Invalid graph6 string.")
    n = ord(text[0]) - 63
    if n >= 63:
        raise ValueError("graph6 strings here have at most 62 vertices.")
    bits = "".join(format(ord(c) - 63, "06b") for c in text[1:])
    if len(bits) < n * (n - 1) // 2 or len(text) - 1 != -(-n * (n - 1) // 2 // 6):
        raise ValueError("graph6 string has the wrong length.")
    adjacency = [0] * n
    position = 0
    for j in range(1, n):
        for i in range(j):
            if bits[position] == "1":
                adjacency[i] |= 1 << j
                adjacency[j] |= 1 << i
            position += 1
    return adjacency


def _adjacency(answer, vertices):
    if isinstance(answer, dict) and "graph6" in answer:
        adjacency = _graph6(answer["graph6"])
    else:
        rows = answer.get("adjacency") if isinstance(answer, dict) else None
        if not isinstance(rows, list):
            raise ValueError("Supply graph6 or an adjacency matrix.")
        adjacency = []
        for i, row in enumerate(rows):
            if not isinstance(row, str) or len(row) != len(rows) or set(row) - {"0", "1"} or row[i] != "0":
                raise ValueError("Adjacency rows are 0/1 strings with a zero diagonal.")
            adjacency.append(int(row[::-1], 2))
        if any((adjacency[i] >> j & 1) != (adjacency[j] >> i & 1)
               for i in range(len(rows)) for j in range(i)):
            raise ValueError("The adjacency matrix must be symmetric.")
    if len(adjacency) != vertices:
        raise ValueError(f"Supply a graph on exactly {vertices} vertices.")
    return adjacency


def _cliques(adjacency, size):
    def grow(candidates, remaining):
        if remaining == 0:
            return 1
        total = 0
        while candidates:
            v = candidates.bit_length() - 1
            candidates &= ~(1 << v)
            # Only extend with lower-numbered vertices, so each clique is counted once.
            total += grow(candidates & adjacency[v], remaining - 1)
        return total
    return grow((1 << len(adjacency)) - 1, size)


def ramsey(answer, vertices, clique):
    """Count monochromatic cliques: cliques of the graph plus independent sets."""
    adjacency = _adjacency(answer, vertices)
    full = (1 << vertices) - 1
    complement = [full & ~row & ~(1 << i) for i, row in enumerate(adjacency)]
    return _cliques(adjacency, clique) + _cliques(complement, clique)


def tensor_rank(answer, dimension):
    terms = answer.get("terms") if isinstance(answer, dict) else None
    n = dimension
    if n not in (2, 3) or not isinstance(terms, list) or not 1 <= len(terms) <= n**3:
        raise ValueError("Supply at most one term per classical product.")
    size = n*n
    tensor = [[[0] * size for _ in range(size)] for _ in range(size)]
    for term in terms:
        if not isinstance(term, list) or len(term) != 3:
            raise ValueError("Each term contains three coefficient vectors.")
        for vector in term:
            if (not isinstance(vector, list) or len(vector) != size
                    or any(type(c) is not int or abs(c) > 1_000_000 for c in vector)):
                raise ValueError("Invalid integer coefficient vector.")
        u, v, w = term
        for a, b, c in product(range(size), repeat=3):
            tensor[a][b][c] += u[a] * v[b] * w[c]
    for a, b, c in product(range(size), repeat=3):
        expected = a % n == b // n and c == (a // n)*n + b % n
        if tensor[a][b][c] != int(expected):
            raise ValueError("Certificate fails the matrix multiplication tensor identity.")
    return len(terms)
