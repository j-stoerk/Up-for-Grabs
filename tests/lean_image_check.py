"""Run inside the verifier image: send real Lean jobs through the runner, as the service does.

CI pipes this file into `docker run -i ufg-verifier python -`. It exits non-zero unless a correct
proof passes, a proof of a different statement fails, and an unproved or misdirected claim is
rejected for every open problem.
"""
import json
import subprocess
import sys

from verifier.lean import PROBLEMS


def run(problem, lean, claim="proof"):
    job = {"problem_id": problem, "answer": {"lean": lean, "claim": claim}}
    done = subprocess.run([sys.executable, "-m", "verifier.runner"], input=json.dumps(job),
                          capture_output=True, text=True, timeout=600)
    if done.returncode:
        sys.exit(f"{problem}/{claim}: runner failed\n{done.stderr[-2000:]}")
    return json.loads(done.stdout)


header = "import Mathlib.Data.Nat.Basic\n"
results = {
    "correct warm-up proof passes": run("lean-warmup", header + "theorem candidate (n : Nat) : 0 + n = n := Nat.zero_add n")["passed"],
    "proof of another statement fails": not run("lean-warmup", header + "theorem candidate : True := True.intro")["passed"],
    "warm-up has no disproof": not run("lean-warmup", header + "theorem candidate : True := True.intro", "disproof")["passed"],
}
for problem in sorted(PROBLEMS - {"lean-warmup"}):
    for claim in ("proof", "disproof"):
        outcome = run(problem, header + "theorem candidate : True := True.intro", claim)
        results[f"{problem} {claim} of a different statement fails"] = not outcome["passed"]
for name, ok in results.items():
    print(("ok   " if ok else "FAIL ") + name)
sys.exit(0 if all(results.values()) else 1)
