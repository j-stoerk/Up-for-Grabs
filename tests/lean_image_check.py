"""Run inside the verifier image: send real Lean jobs through the runner, as the service does.

CI pipes this file into `docker run -i ufg-verifier python -`. It exits non-zero unless a correct
proof passes, a proof of a different statement fails, and an unproved or misdirected claim is
rejected for every open problem. On failure it shows the comparator's own output.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verifier.lean import PROBLEMS

HEADER = "import Mathlib.Data.Nat.Basic\n"
WARMUP_PROOF = HEADER + "theorem candidate (n : Nat) : 0 + n = n := Nat.zero_add n\n"


def diagnose():
    """Repeat what verifier.lean does, but keep the comparator's output."""
    project = Path(os.environ.get("UFG_LEAN_PROJECT", "/opt/challenges"))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for filename in ("lake-manifest.json", "lakefile.toml", "lean-toolchain", "comparator.json"):
            shutil.copyfile(project / filename, work / filename)
        (work / ".lake").mkdir()
        (work / ".lake" / "packages").symlink_to(project / ".lake" / "packages", target_is_directory=True)
        shutil.copyfile(project / "lean-warmup.lean", work / "Challenge.lean")
        (work / "Solution.lean").write_text(WARMUP_PROOF)
        done = subprocess.run(["lake", "comparator"], cwd=work, capture_output=True, text=True, timeout=600)
        print(f"lake comparator exited {done.returncode}\n--- stdout\n{done.stdout[-3000:]}\n--- stderr\n{done.stderr[-3000:]}")
    print("uid", os.getuid(), "tools", {tool: shutil.which(tool) for tool in ("lake", "bwrap")})


def run(problem, lean, claim="proof"):
    job = {"problem_id": problem, "answer": {"lean": lean, "claim": claim}}
    done = subprocess.run([sys.executable, "-m", "verifier.runner"], input=json.dumps(job),
                          capture_output=True, text=True, timeout=600)
    if done.returncode:
        print(f"{problem}/{claim}: runner failed\n{done.stderr[-2000:]}")
        diagnose()
        sys.exit(1)
    return json.loads(done.stdout)


results = {
    "correct warm-up proof passes": run("lean-warmup", WARMUP_PROOF)["passed"],
    "proof of another statement fails": not run("lean-warmup", HEADER + "theorem candidate : True := True.intro")["passed"],
    "warm-up has no disproof": not run("lean-warmup", HEADER + "theorem candidate : True := True.intro", "disproof")["passed"],
}
for problem in sorted(PROBLEMS - {"lean-warmup"}):
    for claim in ("proof", "disproof"):
        outcome = run(problem, HEADER + "theorem candidate : True := True.intro", claim)
        results[f"{problem} {claim} of a different statement fails"] = not outcome["passed"]
for name, ok in results.items():
    print(("ok   " if ok else "FAIL ") + name)
if not results["correct warm-up proof passes"]:
    diagnose()
sys.exit(0 if all(results.values()) else 1)
