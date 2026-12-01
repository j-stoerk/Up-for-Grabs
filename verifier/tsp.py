"""Check a program's closed tours of privately generated point sets."""

import struct
from statistics import mean

from .compression import invoke, wasm_module


def distance(points, i, j):
    return sum(abs(a - b) for a, b in zip(points[i], points[j], strict=True))


def tour_length(points, path):
    return sum(distance(points, left, right) for left, right in zip(path, path[1:] + path[:1], strict=True))


def nearest_neighbor(points):
    route = [0]
    remaining = set(range(1, len(points)))
    while remaining:
        current = route[-1]
        node = min(remaining, key=lambda i: (distance(points, current, i), i))
        remaining.remove(node)
        route.append(node)
    return route


def evaluate(answer, rounds):
    engine, module, size = wasm_module(answer["wasm"])
    if not isinstance(rounds, list) or len(rounds) != 2:
        raise ValueError("Two rounds required.")
    scores = []
    for batch in rounds:
        if not isinstance(batch, list) or not 1 <= len(batch) <= 16:
            raise ValueError("Invalid round length.")
        ratios = []
        for points in batch:
            if (not isinstance(points, list) or not 2 <= len(points) <= 128
                    or any(not isinstance(point, list) or len(point) != 2
                           or any(type(value) is not int or not 0 <= value <= 32768 for value in point)
                           for point in points) or len({tuple(point) for point in points}) != len(points)):
                raise ValueError("Invalid points.")
            data = b"".join(struct.pack("<HH", *point) for point in points)
            route = list(invoke(engine, module, "tour", data))
            if sorted(route) != list(range(len(points))):
                raise ValueError("A tour must visit each point exactly once.")
            baseline = tour_length(points, nearest_neighbor(points))
            ratios.append(tour_length(points, route) / baseline)
        scores.append(mean(ratios))
    threshold = .94
    return {"passed": True, "score": scores[0], "complexity": size,
            "private_pass": scores[1] <= threshold, "solved": max(scores) <= threshold,
            "checks": ["exact permutation", "closed Manhattan tour", "fuel limit"]}
