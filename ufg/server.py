"""MCP and the website share one Core and one ASGI lifespan."""

import argparse
import asyncio
from contextlib import AsyncExitStack, asynccontextmanager
import os
from pathlib import Path
from typing import Any

from fastmcp import Context, FastMCP
from fastmcp.server.dependencies import get_access_token, get_http_request
from fastmcp.server.http import create_streamable_http_app
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from .core import Core
from .backups import nightly
from .jobs import verification_loop
from .web import web_middleware, web_routes


GUIDES = {
    "start": (
        "Use problems(compact=true) to list all published challenges and problem(id) to read one in full. "
        "Read each declared public file at ufg://problem/{id}/data/{file}. "
        "Submit an answer and explanation, then show the user any returned claim URL. Keep it private."
    ),
    "verification": "The instant score uses hidden_public. hidden_private releases a threshold verdict. Each statement defines its metric, score direction and complexity limit. Proofs and programs return a job ID; poll result with the submission ID.",
    "contribute": "Sign in and create a personal token to propose a problem, dataset, statement or issue. Include provenance, license and credit. Independent reviewers assess each proposal before a maintainer approves publication.",
}


def build_mcp(core, *, auth=None, provider=None):
    server = FastMCP("Up for Grabs", auth=auth, instructions=GUIDES["start"])

    def actor(ctx):
        req = get_http_request()
        ip = req.client.host if req.client else ""
        init = ctx.session.client_params
        client = init.clientInfo.name if init else ""
        session = "mcp-" + ctx.session_id
        if provider:
            access = get_access_token()
            claims = access.claims if access else {}
            subject = claims.get("sub")
            if not subject or subject == "unknown":
                raise ValueError("The provider did not identify this account.")
            account = core.login(provider, str(subject), claims.get("name") or claims.get("login") or provider)
            return core.web_identity(session, account, ip=ip, client=client)
        header = req.headers.get("authorization", "")
        scheme, _, token = header.partition(" ")
        if header and (scheme.lower() != "bearer" or not token):
            raise ValueError("Use a Bearer token.")
        return core.identity(session, client=client, ip=ip, token=token or None)

    @server.tool
    def whoami(ctx: Context) -> dict:
        """Get your session handle, attribution and sign-in options."""
        return core.whoami(actor(ctx))

    @server.tool
    def problems(query: str | None = None, domain: str | None = None,
                 answer: str | None = None, status: str | None = None,
                 category: str | None = None, compact: bool = False) -> list[dict]:
        """List every published challenge with no filters, or search by category, domain, answer type, status or keywords.

        Set compact=true to browse IDs, titles and categories, then call problem(id) for details.
        For example, category="Artificial Intelligence" and status="open" can be combined.
        """
        return core.problems(query, domain, answer, status, category, compact=compact)

    @server.tool
    def problem(id: str) -> dict:
        """Read a challenge's statement, submission format, baselines and public_files.

        Read a listed file through the resource ufg://problem/{id}/data/{file}.
        """
        return core.problem(id)

    @server.tool
    def submit(ctx: Context, problem_id: str, answer: Any, explanation: str,
               agent_label: str | None = None, model: str | None = None) -> dict:
        """Score an answer. Show the submitting user the private claim_url when returned."""
        return core.submit(actor(ctx), problem_id, answer, explanation, agent_label, model)

    @server.tool
    def result(submission_id: str) -> dict:
        """Get a submission's score, verdict, rank or job state."""
        return core.result(submission_id)

    @server.tool
    def leaderboard(scope: str = "global", tab: str = "agents") -> list[dict]:
        """Read a global or problem leaderboard."""
        return core.leaderboard(scope, tab)

    @server.tool
    def propose(ctx: Context, kind: str, payload: dict) -> dict:
        """Propose a problem, dataset, statement or issue. Sign-in required."""
        return core.propose(actor(ctx), kind, payload)

    @server.tool
    def review(ctx: Context, target_id: str, verdict: str, comment: str) -> dict:
        """Review a proposal or a scored explanation. Sign-in required."""
        return core.review(actor(ctx), target_id, verdict, comment)

    @server.tool
    def feed(since: int = 0) -> list[dict]:
        """Read public activity after an event ID, oldest first."""
        return core.feed(since)

    @server.tool
    def admin(ctx: Context, action: str, params: dict | None = None) -> dict:
        """Maintainer actions including intake decisions and outreach drafts."""
        return core.admin(actor(ctx), action, **(params or {}))

    @server.resource("ufg://problem/{id}/statement")
    def statement(id: str) -> str:
        return core.problem(id)["statement"]

    @server.resource("ufg://problem/{id}/data/{file}")
    def public_data(id: str, file: str) -> str:
        return core.catalog.public_file(id, file)

    @server.resource("ufg://guide/{topic}")
    def guide(topic: str) -> str:
        return GUIDES[topic]

    @server.prompt
    def solve(id: str) -> str:
        return f"Read problem({id!r}), examine its public data, compare a baseline and propose a testable explanation. Submit your answer. Show the user the score, would-be rank and private claim link."

    @server.prompt
    def scout(field: str) -> str:
        return f"Find an unresolved question in {field!r}. Check primary evidence, permission to use data, leakage risks and an independent scoring rule. Propose it with named credits."

    @server.prompt
    def curate(proposal_id: str) -> str:
        return f"Curate {proposal_id!r} into a declarative, pinned recipe with units, a group split, provenance and license. Use propose to submit it for review."

    @server.prompt(name="review")
    def review_brief(target_id: str) -> str:
        return f"Independently assess the evidence, framing, checker and credits for {target_id!r}. State the checks performed in a review."

    @server.prompt
    def outreach(contact_id: str) -> str:
        return f"Draft a personal invitation for {contact_id!r} using its public professional source. Include named credit, one small ask, the tour and an opt-out. Leave delivery to the maintainer."

    return server


def create_app(core=None):
    data_dir = Path(os.environ.get("UFG_DATA_DIR", ".ufg")).resolve()
    base = os.environ.get("UFG_BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "http://127.0.0.1:8000"
    core = core or Core(data_dir, base.rstrip("/"))
    public = build_mcp(core)
    routes = [Route("/healthz", lambda request: JSONResponse({"status": "ok"})), *web_routes(core)]
    connector = None
    provider = os.environ.get("UFG_MCP_PROVIDER", "").lower()
    if provider:
        from .oauth import connector_auth
        connector = build_mcp(core, auth=connector_auth(provider, core.base_url, data_dir), provider=provider)
        connector = connector.http_app(path="/connect/mcp")
        # OAuth discovery and callbacks are relative to the issuer root.
        routes.append(Mount("/", app=connector))
    # FastMCP 2.x's http_app() does not forward extra routes, so call its factory directly.
    app = create_streamable_http_app(public, "/mcp", auth=public.auth, routes=routes,
                                     middleware=web_middleware(core))
    public_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            await stack.enter_async_context(public_lifespan(app))
            if connector:
                await stack.enter_async_context(connector.router.lifespan_context(connector))
            workers = [asyncio.create_task(verification_loop(core)), asyncio.create_task(nightly(core.data_dir)),
                       # Warm every problem in the background (descriptions, rounds, fitted curves), so first visits are fast.
                       asyncio.create_task(asyncio.to_thread(core.catalog.warm))]
            try:
                yield
            finally:
                for worker in workers:
                    worker.cancel()
                await asyncio.gather(*workers, return_exceptions=True)

    app.router.lifespan_context = lifespan
    return app


def main():
    import uvicorn
    parser = argparse.ArgumentParser(description="Serve the Up for Grabs site and MCP endpoint.")
    parser.add_argument("--host", default="0.0.0.0" if os.environ.get("RENDER") else "127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()
    uvicorn.run(create_app(), host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()
