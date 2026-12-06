"""One job per process. Only aggregate verdicts cross the service boundary."""

import json
import sys


def run(payload):
    if payload["problem_id"] == "compression":
        from .compression import evaluate
        return evaluate(payload["answer"], payload["rounds"])
    if payload["problem_id"] == "hidden-tsp":
        from .tsp import evaluate
        return evaluate(payload["answer"], payload["rounds"])
    if payload["problem_id"] == "hidden-sat":
        from .sat import evaluate
        return evaluate(payload["answer"], payload["rounds"])
    from .lean import PROBLEMS as LEAN
    if payload["problem_id"] in LEAN:
        from .lean import evaluate
        return evaluate(payload["problem_id"], payload["answer"])
    raise ValueError("Unknown checker")


if __name__ == "__main__":
    from wasmtime import Trap, WasmtimeError
    try:
        result = run(json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, Trap, WasmtimeError):
        result = {"passed": False, "score": None, "complexity": 0, "private_pass": False,
                  "solved": False, "checks": ["answer rejected"]}
    print(json.dumps(result, allow_nan=False))
