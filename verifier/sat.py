"""Check satisfying assignments against hidden 3-CNF instances."""

from statistics import mean

from .compression import invoke, wasm_module


def unsatisfied(clauses, assignment):
    return sum(not any(assignment[abs(literal) - 1] == (literal > 0) for literal in clause)
               for clause in clauses) / len(clauses)


def evaluate(answer, rounds):
    engine, module, size = wasm_module(answer["wasm"])
    if not isinstance(rounds, list) or len(rounds) != 2:
        raise ValueError("Two rounds required.")
    scores = []
    for batch in rounds:
        if not isinstance(batch, list) or not 1 <= len(batch) <= 16:
            raise ValueError("Invalid round length.")
        ratios = []
        for variables, clauses in batch:
            if (type(variables) is not int or not 3 <= variables <= 64
                    or not isinstance(clauses, list) or not 1 <= len(clauses) <= 254
                    or any(not isinstance(clause, list) or len(clause) != 3
                           or any(type(value) is not int or not 1 <= abs(value) <= variables for value in clause)
                           or len({abs(value) for value in clause}) != 3 for clause in clauses)):
                raise ValueError("Invalid formula.")
            data = bytes([variables, len(clauses), *(value & 255 for cl in clauses for value in cl)])
            assignment = invoke(engine, module, "assign", data)
            if len(assignment) != variables or any(bit not in (0, 1) for bit in assignment):
                raise ValueError("Supply exactly one bit per variable.")
            ratios.append(unsatisfied(clauses, assignment))
        scores.append(mean(ratios))
    return {"passed": True, "score": scores[0], "complexity": size,
            "private_pass": scores[1] == 0, "solved": max(scores) == 0,
            "checks": ["binary assignment", "every clause evaluated", "fuel limit"]}
