import base64
import hashlib
import json
import os
from pathlib import Path
import shutil

import httpx
import pytest
import wasmtime
from starlette.testclient import TestClient

# End-to-end runs against the private verifier service; CI runs them.
pytestmark = pytest.mark.slow

from ufg import backups
from ufg.core import Core
from ufg.jobs import corpus, process_job
from verifier.compression import evaluate
from verifier.lean import evaluate as check_proof
from verifier.server import app
from verifier.tsp import evaluate as check_tour
from verifier.sat import evaluate as check_sat


def codec(text=None):
    if text is None:
        text = Path("problems/computing/compression/public/identity.wat").read_text()
    return {"wasm": base64.b64encode(wasmtime.wat2wasm(text)).decode()}


def test_codec_uses_independent_instances_and_private_round():
    rounds = [corpus(b"testing", i) for i in ("public", "private")]
    assert rounds[0] != rounds[1]
    outcome = evaluate(codec(), rounds)
    assert outcome["score"] > 1 and outcome["passed"] and not outcome["solved"]
    assert "private_score" not in outcome
    corrupt = codec('(module (memory (export "memory") 2) (func $f (param i32) (result i32) i32.const 1) (export "compress" (func $f)) (export "decompress" (func $f)))')
    with pytest.raises(ValueError):
        evaluate(corrupt, rounds)


async def test_job_through_private_service(tmp_path):
    core = Core(tmp_path, "http://localhost")
    actor = core.identity("mcp-job-test")
    queued = core.submit(actor, "compression", codec(), "Identity round trip.")
    assert queued["status"] == "queued" and queued["job_id"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://verifier") as client:
        assert await process_job(core, client)
    result = core.result(queued["submission_id"])
    assert result["status"] == "verified" and result["score"] > 1


async def test_tsp_through_private_service(tmp_path):
    source = Path("problems/computing/hidden-tsp/public/in-order.wat").read_text()
    core = Core(tmp_path, "http://localhost")
    actor = core.identity("mcp-tsp-test")
    queued = core.submit(actor, "hidden-tsp", codec(source), "Visit points in input order.")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://verifier") as client:
        assert await process_job(core, client)
    result = core.result(queued["submission_id"])
    assert result["status"] == "verified"
    assert result["score"] > 1 and not result["private_pass"]
    assert "private_score" not in result


def test_tsp_checks_every_visit():
    source = Path("problems/computing/hidden-tsp/public/in-order.wat").read_text()
    round_ = [[[0, 0], [1, 0], [1, 1], [0, 1]]]
    score = check_tour(codec(source), [round_, round_])
    assert score["score"] == 1
    broken = source.replace("(local.get $i))\n      (local.set", "(i32.const 0))\n      (local.set")
    with pytest.raises(ValueError, match="visit each point"):
        check_tour(codec(broken), [round_, round_])


def test_sat_scores_hidden_rounds_independently():
    source = Path("problems/computing/hidden-sat/public/all-false.wat").read_text()
    satisfied = [[3, [[-1, -2, -3]]]]
    unsatisfied = [[3, [[1, 2, 3]]]]
    result = check_sat(codec(source), [satisfied, unsatisfied])
    assert result["score"] == 0
    assert result["passed"] and not result["private_pass"] and not result["solved"]
    assert check_sat(codec(source), [satisfied, satisfied])["solved"]


def test_encrypted_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("UFG_BACKUP_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    state = tmp_path / "source"
    hidden = state / "hidden"
    hidden.mkdir(parents=True)
    (hidden / "round").write_text("private sentinel")
    archive = tmp_path / "snapshot"
    backups.snapshot(state, archive)
    assert b"private sentinel" not in archive.read_bytes()
    backups.restore(archive, tmp_path / "recovered")
    assert (tmp_path / "recovered/hidden/round").read_text() == "private sentinel"


def test_lean_policy_before_elaboration():
    assert "native_decide flagged" in check_proof("lean-warmup", "by native_decide")["checks"]
    for source in ("by sorry", "axiom candidate : True"):
        with pytest.raises(ValueError):
            check_proof("lean-warmup", source)


def test_lean_rejects_unknown_challenges_and_claims():
    for problem, answer in (("not-a-problem", {"lean": "theorem candidate : True := trivial"}),
                            ("goldbach", {"lean": "theorem candidate : True := trivial", "claim": "maybe"})):
        with pytest.raises(ValueError):
            check_proof(problem, answer)


def test_every_lean_problem_has_a_challenge_and_a_published_statement():
    from verifier.lean import PROBLEMS
    challenges = Path(__file__).resolve().parents[1] / "verifier" / "challenges"
    problems = Path(__file__).resolve().parents[1] / "problems" / "math"
    for problem in PROBLEMS:
        frozen = (challenges / f"{problem}.lean").read_text(encoding="utf-8")
        assert (problems / problem / "public" / "Challenge.lean").read_text(encoding="utf-8").split("theorem")[1]             .split(":= by")[0] == frozen.split("theorem")[1].split(":= by")[0]
        if problem != "lean-warmup":
            assert "¬" in (challenges / f"{problem}.negation.lean").read_text(encoding="utf-8")


@pytest.mark.skipif(not shutil.which("lake") or not Path("/opt/challenges").exists(), reason="requires pinned Linux verifier image")
def test_kernel_and_frozen_statement():
    with TestClient(app) as client:
        for theorem, expected in (("(n : Nat) : 0 + n = n := Nat.zero_add n", True),
                                  (": True := True.intro", False)):
            body = {"problem_id": "lean-warmup", "answer": {"lean": "import Mathlib.Data.Nat.Basic\ntheorem candidate " + theorem}}
            resp = client.post("/verify", json=body)
            assert resp.status_code == 200 and resp.json()["passed"] is expected
