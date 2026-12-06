"""Use Lean's own sandboxed comparator on fixed, versioned challenges."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

# Problems with a frozen statement in the challenge project. Open conjectures also ship
# <id>.negation.lean, so a counterexample can be submitted as a disproof.
PROBLEMS = {"lean-warmup", "goldbach", "twin-primes", "collatz", "odd-perfect", "legendre-primes",
            "near-square-primes", "erdos-straus", "union-closed"}


def evaluate(problem_id, answer):
    source = answer.get("lean") if isinstance(answer, dict) else answer
    claim = answer.get("claim", "proof") if isinstance(answer, dict) else "proof"
    if problem_id not in PROBLEMS or claim not in ("proof", "disproof"):
        raise ValueError("Unknown Lean challenge")
    if not isinstance(source, str) or len(source.encode()) > 65536:
        raise ValueError("Invalid Lean file")
    if re.search(r"\bnative_decide\b", source):
        return {"passed": False, "score": None, "complexity": 0, "private_pass": False,
                "solved": False, "checks": ["native_decide flagged"]}
    if re.search(r"\b(sorry|admit|axiom)\b", source):
        raise ValueError("Untrusted declaration")
    project = Path(os.environ.get("UFG_LEAN_PROJECT", "/opt/challenges"))
    if not shutil.which("lake") or not (project / "lake-manifest.json").exists():
        raise RuntimeError("Lean toolchain unavailable")
    statement = project / (f"{problem_id}.negation.lean" if claim == "disproof" else f"{problem_id}.lean")
    if not statement.exists():
        raise ValueError("This problem accepts no disproof")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for filename in ("lake-manifest.json", "lakefile.toml", "lean-toolchain", "comparator.json"):
            shutil.copyfile(project / filename, work / filename)
        (work / ".lake").mkdir()
        (work / ".lake" / "packages").symlink_to(project / ".lake" / "packages", target_is_directory=True)
        shutil.copyfile(statement, work / "Challenge.lean")
        (work / "Solution.lean").write_text(source, encoding="utf-8")
        # This command compares the elaborated theorem, audits its transitive
        # axioms and replays its exported declarations through the Lean kernel.
        # Its sandbox is mandatory. Never elaborate Solution in the trusted process.
        done = subprocess.run(["lake", "comparator"], cwd=work, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        code = done.returncode
        # bwrap reports a sandbox it cannot create with exit 1, like a rejected proof. Treat it as
        # an unavailable checker, so the job is retried rather than the proof recorded as wrong.
        if code == 2 or code and done.stderr.lstrip().startswith(b"bwrap:"):
            raise RuntimeError("Comparator sandbox unavailable")
        if code:
            raise ValueError("Lean verification failed")
    return {"passed": True, "score": 0, "complexity": 0, "private_pass": True,
            "solved": True, "checks": ["frozen theorem type", "allowed axioms", "kernel replay",
                                       *(["disproof: the negation is proved"] if claim == "disproof" else [])]}
