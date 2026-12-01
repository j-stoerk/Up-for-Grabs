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


async def process_job(core, client):
    job = await asyncio.to_thread(core.next_job)
    if job is None:
        return False
    try:
        payload = {"problem_id": job["problem_id"].split("@")[0], "answer": job["answer"]}
        if payload["problem_id"] == "compression":
            payload["rounds"] = [corpus(core.catalog.key, p) for p in ("public", "private")]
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
