"""Private HTTP adapter. Limit wall time, process resources and concurrency."""

import asyncio
import json
import os
import signal
import sys

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

slot = asyncio.Lock()
LIMIT = 2 * 1024 * 1024


async def check(req: Request):
    if slot.locked():
        return JSONResponse({"error": "busy"}, 503)
    async with slot:
        body = bytearray()
        async for part in req.stream():
            if len(body) + len(part) > LIMIT:
                return JSONResponse({"error": "request too large"}, 413)
            body.extend(part)
        try:
            payload = json.loads(body)
            problem = payload["problem_id"]
            if not isinstance(problem, str) or "answer" not in payload:
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return JSONResponse({"error": "invalid job"}, 400)
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "ELAN_HOME",
                                           "UFG_LEAN_PROJECT", "LC_ALL") if k in os.environ}
        cmd = [sys.executable, "-m", "verifier.runner"]
        linux = sys.platform.startswith("linux")
        if linux:
            # No --nproc: RLIMIT_NPROC counts every process of this UID on the host, so on shared
            # hosts it is already exhausted and wasmtime cannot start its compile threads. The
            # timeout and process-group kill below bound the job; the container's pids cgroup caps forks.
            cmd = ["prlimit", "--core=0", "--cpu=75", "--fsize=134217728",
                   "--nofile=256", *([] if problem in {"compression", "hidden-tsp", "hidden-sat"} else ["--as=3221225472"]),
                   "--", *cmd]
        child = await asyncio.create_subprocess_exec(*cmd, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
            env=env, start_new_session=linux)
        try:
            output, _ = await asyncio.wait_for(child.communicate(bytes(body)), timeout=85)
        except TimeoutError:
            return JSONResponse({"passed": False, "score": None, "complexity": 0,
                                 "private_pass": False, "solved": False, "checks": ["timeout"]})
        finally:
            if child.returncode is None:
                if linux:
                    os.killpg(child.pid, signal.SIGKILL)
                else:
                    child.kill()
                await child.wait()
        if child.returncode:
            return JSONResponse({"error": "checker unavailable"}, 503)
        return JSONResponse(json.loads(output))


app = Starlette(routes=[
    Route("/verify", check, methods=["POST"]),
    Route("/healthz", lambda _: JSONResponse({"status": "ok"})),
])
