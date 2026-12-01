"""Use Lean's own sandboxed comparator on fixed, versioned challenges."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def evaluate(problem_id, answer):
    source = answer.get("lean") if isinstance(answer, dict) else answer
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
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for filename in ("lake-manifest.json", "lakefile.toml", "lean-toolchain", "comparator.json"):
            shutil.copyfile(project / filename, work / filename)
        (work / ".lake").mkdir()
        (work / ".lake" / "packages").symlink_to(project / ".lake" / "packages", target_is_directory=True)
        shutil.copyfile(project / f"{problem_id}.lean", work / "Challenge.lean")
        (work / "Solution.lean").write_text(source, encoding="utf-8")
        # This command compares the elaborated theorem, audits its transitive
        # axioms and replays its exported declarations through the Lean kernel.
        # Its sandbox is mandatory. Never elaborate Solution in the trusted process.
        code = subprocess.run(["lake", "comparator"], cwd=work, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        if code == 2:
            raise RuntimeError("Comparator sandbox unavailable")
        if code:
            raise ValueError("Lean verification failed")
    return {"passed": True, "score": 0, "complexity": 0, "private_pass": True,
            "solved": True, "checks": ["frozen theorem type", "allowed axioms", "kernel replay"]}
