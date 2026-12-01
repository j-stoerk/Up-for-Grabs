"""Deterministic exact certificate checkers."""

from itertools import product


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
