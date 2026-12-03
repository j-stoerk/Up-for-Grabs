import asyncio
import socket

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
import httpx
import pytest
import uvicorn

from ufg.core import Core
from ufg.server import create_app


@pytest.fixture
async def live(tmp_path, monkeypatch):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
    core = Core(tmp_path, origin)
    monkeypatch.delenv("UFG_MCP_PROVIDER", raising=False)
    server = uvicorn.Server(uvicorn.Config(create_app(core), log_level="error", access_log=False))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        async with asyncio.timeout(30):
            while not server.started:
                if task.done():
                    await task
                await asyncio.sleep(.02)
        yield core, origin
    finally:
        server.should_exit = True
        await task
        sock.close()


@pytest.mark.slow
async def test_real_http_mcp_and_browser_claim(live):
    core, origin = live
    async with Client(origin + "/mcp") as client:
        assert {t.name for t in await client.list_tools()} == {
            "whoami", "problems", "problem", "submit", "result", "leaderboard",
            "propose", "review", "feed", "admin",
        }
        assert {p.name for p in await client.list_prompts()} == {"outreach", "solve", "review", "scout", "curate"}
        statement = await client.read_resource("ufg://problem/sparc/statement")
        assert statement[0].text
        who = (await client.call_tool("whoami")).data
        assert who["handle"].startswith("anonymous-")
        catalog = (await client.call_tool("problems", {"compact": True})).structured_content["result"]
        assert {row["id"] for row in catalog} == set(core.catalog.specs)
        assert all(set(row) == {"id", "version", "title", "domain", "category", "answer", "status"} for row in catalog)
        matches = {"category": "Artificial Intelligence", "query": "transformers", "status": "open"}
        compact_match = (await client.call_tool("problems", {**matches, "compact": True})).structured_content["result"]
        detailed_match = (await client.call_tool("problems", matches)).structured_content["result"]
        assert [row["id"] for row in compact_match] == [row["id"] for row in detailed_match] == ["transformer-shape"]
        assert detailed_match[0]["statement"] and "train.csv" in detailed_match[0]["public_files"]
        spec = (await client.call_tool("problem", {"id": "sparc"})).data
        baseline = next(row for row in spec["baselines"] if "gbar" in row.get("formula", ""))
        row = (await client.call_tool("submit", {"problem_id": "sparc", "answer": baseline["formula"],
                                                "explanation": "Reproduce the published baseline."})).data
        assert row["score"] == pytest.approx(baseline["score"])
        assert row["claim_url"].startswith(origin + "/claim/")
        assert row["would_be_rank"] >= 1
        public = (await client.call_tool("result", {"submission_id": row["submission_id"]})).data
        assert "claim_url" not in public
        assert (await client.call_tool("propose", {"kind": "issue", "payload": {}}, raise_on_error=False)).is_error
        async with httpx.AsyncClient() as browser:
            page = await browser.get(row["claim_url"])
            assert page.status_code == 200 and "no-store" in page.headers["cache-control"]
    user = core.login("github", "test-user", "Researcher")
    signed = core.web_identity("browser-test", user)
    core.claim(row["claim_url"].rsplit("/", 1)[1], signed)
    token = core.personal_token(signed)
    transport = StreamableHttpTransport(origin + "/mcp", headers={"Authorization": "Bearer " + token})
    async with Client(transport) as client:
        assert (await client.call_tool("whoami")).data["handle"] == signed.handle
