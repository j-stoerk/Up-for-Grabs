"""Drive the durable submission queue from the trusted process."""

import asyncio
import base64
import hashlib
import hmac
import logging
import os
import random

import httpx


def corpus(key, partition):
    # These are generated benchmark fixtures. The version fixes the generator
    # and the persistent split secret fixes the two independent evaluation sets.
    seed = hmac.digest(key, f"compression/1/{partition}".encode(), hashlib.sha256)
    rng = random.Random(seed)
    chunks = []
    for _ in range(6):
        alphabet = [rng.randbytes(rng.randint(1, 16)) for _ in range(16)]
        blocks = [rng.choice(alphabet) * rng.randint(1, 8) for _ in range(100)]
        chunks.append(base64.b64encode(b"".join(blocks)).decode())
    return chunks


def point_sets(key, partition):
    rng = random.Random(hmac.digest(key, f"hidden-tsp/1/{partition}".encode(), hashlib.sha256))
    cases = []
    for index in range(12):
        count = 16 + (index % 4) * 16
        centers = [(rng.randrange(64, 960), rng.randrange(64, 960)) for _ in range(4)]
        points = {}
        while len(points) < count:
            if index % 2:
                cx, cy = rng.choice(centers)
                point = (cx + rng.randint(-64, 64), cy + rng.randint(-64, 64))
            else:
                point = (rng.randrange(1024), rng.randrange(1024))
            points[point] = None
        cases.append(list(points))
    return cases


def formulas(key, partition):
    rng = random.Random(hmac.digest(key, f"hidden-sat/1/{partition}".encode(), hashlib.sha256))
    cases = []
    for variables in range(16, 32, 2):
        truth = [bool(rng.getrandbits(1)) for _ in range(variables)]
        clauses = {}
        while len(clauses) < int(variables * 4.2):
            indices = sorted(rng.sample(range(1, variables + 1), 3))
            clause = tuple(i if rng.getrandbits(1) else -i for i in indices)
            if any(truth[abs(value) - 1] == (value > 0) for value in clause):
                clauses[clause] = None
        cases.append((variables, list(clauses)))
    return cases


ROUND_GENERATORS = {"compression": corpus, "hidden-tsp": point_sets, "hidden-sat": formulas}


async def process_job(core, client):
    job = await asyncio.to_thread(core.next_job)
    if job is None:
        return False
    try:
        payload = {"problem_id": job["problem_id"].split("@")[0], "answer": job["answer"]}
        if generator := ROUND_GENERATORS.get(payload["problem_id"]):
            payload["rounds"] = [generator(core.catalog.key, p) for p in ("public", "private")]
        resp = await client.post("/verify", json=payload)
        resp.raise_for_status()
        await asyncio.to_thread(core.finish_job, job["job_id"], resp.json(), job["lease"])
    except (httpx.HTTPError, ValueError):
        await asyncio.to_thread(core.retry_job, job["job_id"], job["lease"])
    return True


async def verification_loop(core):
    url = os.environ.get("UFG_VERIFIER_URL") or os.environ.get("UFG_VERIFIER_HOSTPORT")
    if not url:
        return
    if "://" not in url:
        url = "http://" + url
    async with httpx.AsyncClient(base_url=url, timeout=100, trust_env=False) as client:
        while True:
            try:
                busy = await process_job(core, client)
            except Exception:
                logging.getLogger(__name__).exception("Verification queue unavailable")
                busy = False
            await asyncio.sleep(0.1 if busy else 1)
