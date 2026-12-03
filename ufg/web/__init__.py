"""Server-rendered HTTP routes for the shared FastMCP application."""

import asyncio
import base64
from collections import Counter
import hashlib
import inspect
import json
import os
import secrets
from functools import lru_cache
from secrets import randbelow
from pathlib import Path
from urllib.parse import parse_qsl, urlencode
from xml.etree.ElementTree import Element, SubElement, tostring

from authlib.integrations.base_client.errors import OAuthError
from httpx import HTTPError
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, HTMLResponse, RedirectResponse, Response, StreamingResponse
from starlette.routing import Route

from ufg.catalog import CATEGORIES
from ufg.core import CoreError
from .auth import PROVIDERS, clients, return_path, verified_account, web_middleware
from .charts import number, points, preview_chart, share_card, sparkline, story_chart, submission_plots
from .families import FAMILY_BY_CHECKER, catalog_cards
from . import scenes

__all__ = ["web_routes", "web_middleware"]
ROOT = Path(__file__).parent
BOARD_SIZE = 10
FEATURES = ("board", "connect", "guide", "submit", "propose", "playground", "activity", "tour", "account", "search")
TABS = {"agents": "Agents", "humans": "Humans", "teams": "Teams",
        "records": "Records", "closest": "Closest to solved"}
STEPS = [
    ("Open problems.", "Start with a question that someone can check.", "Read the catalog", "/#catalog"),
    ("Follow the data.", "Read the measurements, their units and the source behind each problem.", "Read a statement", "/p/sparc"),
    ("Connect an agent.", "Use the same MCP tools to read a problem, propose a law and explain it.", "Connect via MCP", "/contribute"),
    ("Test in private.", "The server scores the formula on held-out observations. The private round returns a verdict.", "Try a formula", "/playground"),
    ("Set a record.", "Track how much each verified submission improves the score.", "View records", "/?tab=records"),
    ("Name the people.", "Claim your session to put your name beside your work. The problem also credits its sources and reviewers.", "Read the credits", "/p/sparc#credits"),
]


def chart_options(spec):
    return {"log_axes": bool(spec.get("story", {}).get("log_axes")), "dots": len(spec.get("variables", [])) > 1}


async def form_fields(request, check=True):
    if request.headers.get("content-type", "").split(";")[0] != "application/x-www-form-urlencoded":
        raise HTTPException(415, "Use a URL-encoded form.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 32768:
            raise HTTPException(413, "The form exceeds 32 KB.")
        body.extend(chunk)
    try:
        fields = dict(parse_qsl(body.decode(), keep_blank_values=True, max_num_fields=40))
    except ValueError:
        raise HTTPException(400, "Invalid form.") from None
    expected = request.session.get("csrf")
    if check and (not expected or not secrets.compare_digest(
        unmask_csrf(fields.pop("csrf", "")).encode(), expected.encode()
    )):
        raise HTTPException(403, "Refresh the page and submit the form again.")
    return fields


# BREACH defence: each response carries the session's CSRF secret XORed with a fresh random pad,
# so compressed pages never repeat the secret's bytes and can safely be gzipped.
def mask_csrf(secret):
    raw = secret.encode()
    pad = secrets.token_bytes(len(raw))
    return base64.urlsafe_b64encode(pad + bytes(a ^ b for a, b in zip(raw, pad))).decode()


def unmask_csrf(token):
    try:
        data = base64.urlsafe_b64decode(token.encode())
    except (ValueError, TypeError):
        return token
    if not data or len(data) % 2:
        return token
    half = len(data) // 2
    try:
        return bytes(a ^ b for a, b in zip(data[half:], data[:half])).decode()
    except UnicodeDecodeError:
        return token


def web_routes(core):
    oauth, enabled = clients()
    # Cards need only catalog metadata. Full descriptions prepare scored baselines.
    specs, families = catalog_cards(core.catalog.specs.values())
    counts = Counter(card["category"] for card in specs)
    categories = [(name, counts[name]) for name in [*CATEGORIES, "Other"] if counts[name]]
    md = MarkdownIt("commonmark", {"html": False})
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters.update(number=number, points=points, spark=sparkline,
                       markdown=lambda s: Markup(md.render(s or "")))
    paths = {f.name: f for f in (ROOT / "static").iterdir() if f.is_file()}
    hashes = {k: hashlib.sha256(f.read_bytes()).hexdigest()[:14] for k, f in paths.items()}
    def asset(name):
        return f"/static/{hashes[name]}/{name}"
    env.globals.update(asset=asset, tabs=TABS, board_size=BOARD_SIZE, category_names=list(CATEGORIES), providers=PROVIDERS, enabled=enabled,
                       problem_css=Markup(paths["problem-scenes.css"].read_text(encoding="utf-8")),
                       base_url=core.base_url.rstrip("/"),
                       connector_enabled=bool(os.getenv("UFG_MCP_PROVIDER")))

    def page(request, template, *, private=False, status=200, browser_max_age=None, **values):
        private = private or bool(request.session)
        csrf = mask_csrf(request.session.setdefault("csrf", secrets.token_urlsafe(24))) if private else ""
        content = env.get_template(template).render(request=request, csrf=csrf, **values)
        cache = "private, no-store" if private else "public, s-maxage=10, stale-while-revalidate=60"
        if not private and browser_max_age is not None:
            cache += f", max-age={browser_max_age}"
        return HTMLResponse(content, status_code=status, headers={
            "Cache-Control": cache,
            "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff",
            "Vary": "Cookie",
        })

    def actor(request):
        sid = request.session.setdefault("sid", secrets.token_urlsafe(32))
        ip = request.client.host if request.client else ""
        return core.web_identity(sid, request.session.get("account_id"), ip)

    def tab_of(request):
        tab = request.query_params.get("tab", "agents")
        if tab not in TABS:
            raise HTTPException(400, "Unknown leaderboard tab.")
        return tab

    def public_plot(spec, formula=None, samples=None):
        baseline = min((b for b in spec.get("baselines", []) if b.get("formula")),
                       key=lambda b: b.get("score", float("inf")), default={})
        expr = formula if formula is not None else baseline.get("formula")
        if not expr:
            return {}, None, ""
        preview = core.catalog.preview(spec["id"], expr)
        if samples and len(preview["points"]) > samples:
            points = preview["points"]
            preview["points"] = [points[i * (len(points) - 1) // (samples - 1)] for i in range(samples)]
        chart = preview_chart(preview, **chart_options(spec))
        return chart, preview.get("score"), expr

    def home(request):
        tab = tab_of(request)
        category = request.query_params.get("category")
        if category and category not in counts:
            raise HTTPException(400, "Unknown category.")
        # The site's own tiles land at random places among the problems on every visit.
        mosaic = list(specs)
        for name in FEATURES:
            mosaic.insert(randbelow(len(mosaic) + 1), name)
        recent = core.feed()
        rows = core.leaderboard(tab=tab, limit=BOARD_SIZE)
        return page(request, "home.html", specs=specs, mosaic=mosaic, tab=tab, rows=rows, tiles=True,
                    categories=categories, category=category,
                    nav="leaderboard", since=recent[-1]["id"] if recent else 0, browser_max_age=120)

    def sitemap(request):
        pages = ["/", "/playground", "/tour", "/contribute"]
        pages.extend(group["href"] for group in families.values())
        pages.extend(f"/p/{slug}" for slug in core.catalog.specs)
        urlset = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
        for path in pages:
            SubElement(SubElement(urlset, "url"), "loc").text = core.base_url + path
        return Response(tostring(urlset, encoding="utf-8", xml_declaration=True), media_type="application/xml",
                        headers={"Cache-Control": "public, max-age=300"})

    def robots(request):
        return Response(f"User-agent: *\nAllow: /\nSitemap: {core.base_url}/sitemap.xml\n",
                        media_type="text/plain", headers={"Cache-Control": "public, max-age=300"})

    def board(request):
        tab = tab_of(request)
        return page(request, "rows.html", rows=core.leaderboard(tab=tab, limit=BOARD_SIZE), tab=tab, slots=BOARD_SIZE)

    def family(request):
        group = families[request.path_params["id"]]
        return page(request, "family.html", family=group, nav="catalog",
                    title=group["title"], description=group["summary"])

    @lru_cache(maxsize=64)
    def static_scene(problem_id):
        return scenes.build(core.problem(problem_id), core.catalog)

    @lru_cache(maxsize=64)
    def problem_plot(problem_id, expr):
        spec = core.problem(problem_id)
        try:
            return story_chart(core.catalog.story(problem_id, expr), **chart_options(spec)), expr
        except ValueError:
            # A hidden-scoring formula can be undefined for a public input.
            chart, _, fallback = public_plot(spec)
            return chart, fallback

    def problem(request):
        spec = core.problem(request.path_params["id"])
        subs = core.submissions(spec["id"])
        trend, pareto = submission_plots(subs)
        chart, expr = {}, None
        if spec["answer"] == "law":
            expr = core.best_law(spec["id"])
            if expr:
                chart, expr = problem_plot(spec["id"], expr)
        board = core.leaderboard(scope=spec["id"], tab="records")
        agents = core.leaderboard(scope=spec["id"], tab="agents", limit=BOARD_SIZE)
        record = next((r for r in board if not r.get("is_sample")), {})
        score = record.get("score")
        floor = spec.get("noise_floor")
        gap = max(0, score - floor) if score is not None and isinstance(floor, (int, float)) else None
        scene = static_scene(spec["id"]) if spec["answer"] != "law" else None
        law_scene = Markup(json.dumps({"theory": spec.get("story", {}).get("theory_name"),
                                       "dots": bool(chart.get("dots"))}).replace("<", "\u003c"))
        group = families.get(FAMILY_BY_CHECKER.get(spec["verify"].get("checker")))
        return page(request, "problem.html", spec=spec, subs=subs, chart=chart, formula=expr,
                    scene=scene, law_scene=law_scene, agents=agents, family=group,
                    trend=trend, pareto=pareto, score=score, gap=gap, nav="catalog",
                    title=spec["title"], description=spec.get("summary"), og=f"/og/{spec['id']}.png")

    def data(request):
        ident, name = request.path_params["id"], request.path_params["name"]
        if name not in core.problem(ident).get("public_files", []):
            raise HTTPException(404, "Public file unavailable.")
        content = core.catalog.public_file(ident, name)
        return Response(content, media_type="text/plain", headers={"X-Content-Type-Options": "nosniff"})

    def laws():
        return core.problems(answer="law")

    def playground_view(request, specs, spec, expr, explanation="", result=None, error=None):
        chart, score = {}, None
        if spec and not error:
            try:
                chart, score, expr = public_plot(spec, expr, samples=48)
            except ValueError as exc:
                error = str(exc)
        return page(request, "playground.html", title="Playground", nav="playground", private=True,
                    specs=specs, spec=spec, formula=expr or "", explanation=explanation,
                    chart=chart, score=score, result=result, error=error, status=422 if error else 200)

    async def playground(request):
        specs = await run_in_threadpool(laws)
        fields = await form_fields(request) if request.method == "POST" else {}
        ident = fields.get("problem_id") or request.query_params.get("problem")
        if not ident and specs:
            ident = next((s["id"] for s in specs if s["id"] == "sparc"), specs[0]["id"])
        spec = await run_in_threadpool(core.problem, ident) if ident else None
        if spec and spec["answer"] != "law":
            raise HTTPException(400, "Choose a law problem for the Playground.")
        expr, explanation = fields.get("formula"), fields.get("explanation", "")
        result = error = None
        if request.method == "POST" and fields.get("action") == "submit" and spec:
            try:
                result = await run_in_threadpool(core.submit, actor(request), ident,
                                                 {"formula": expr}, explanation)
            except (ValueError, CoreError) as exc:
                error = str(exc)
        return await run_in_threadpool(playground_view, request, specs, spec, expr, explanation, result, error)

    async def preview(request):
        fields = await form_fields(request)
        spec = await run_in_threadpool(core.problem, fields.get("problem_id", ""))
        if spec["answer"] != "law":
            raise HTTPException(400, "Choose a law problem.")
        try:
            chart, score, _ = await run_in_threadpool(public_plot, spec, fields.get("formula", ""), samples=48)
        except ValueError as exc:
            return page(request, "preview.html", chart={}, spec=spec, score=None, error=str(exc), private=True, status=422)
        return page(request, "preview.html", chart=chart, spec=spec, score=score, private=True)

    def submission(request):
        result = core.result(request.path_params["id"])
        return page(request, "submission.html", title="Submission", result=result,
                    spec=core.problem(result["problem_id"]))

    def feed(request):
        return page(request, "feed.html", title="Activity", nav="feed", events=core.feed()[::-1])

    async def events(request):
        try:
            cursor = max(0, int(request.headers.get("last-event-id") or request.query_params.get("since", 0)))
        except ValueError:
            raise HTTPException(400, "Invalid event cursor.") from None
        async def stream():
            nonlocal cursor
            while not await request.is_disconnected():
                batch = await run_in_threadpool(core.feed, cursor)
                for event in sorted(batch, key=lambda e: e["id"]):
                    cursor = event["id"]
                    public = {k: event.get(k) for k in ("kind", "message", "problem_id", "submission_id", "created_at")}
                    yield f"id: {cursor}\ndata: {json.dumps(public)}\n\n"
                if not batch:
                    yield ": keepalive\n\n"
                await asyncio.sleep(.2 if len(batch) >= 100 else 4)
        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    def contribute(request):
        return page(request, "contribute.html", title="Contribute", nav="contribute",
                    private=True, signed=bool(request.session.get("account_id")))

    async def propose(request):
        fields = await form_fields(request)
        from urllib.parse import urlsplit
        title, source = fields.get("title", "").strip(), fields.get("source_url", "").strip()
        if not title or len(title) > 500 or urlsplit(source).scheme not in {"https", "http"} or not urlsplit(source).hostname:
            raise HTTPException(400, "Provide one open question and a public paper or dataset URL.")
        payload = {"title": title, "source_url": source}
        # Optional details that help curators turn the question into a scored problem.
        for key, limit in (("category", 60), ("answer", 20), ("verification", 2000), ("best_known", 300), ("license", 200)):
            if value := fields.get(key, "").strip():
                payload[key] = value[:limit]
        proposal = await run_in_threadpool(core.propose, actor(request), "problem", payload)
        return page(request, "contribute.html", title="Contribute", nav="contribute",
                    private=True, signed=True, proposal=proposal)

    def profile(request):
        person = core.profile(request.path_params["handle"])
        return page(request, "profile.html", title=person.get("display_name", "Researcher"), person=person)

    def login_page(request):
        return page(request, "account.html", title="Sign in", private=True,
                    next=return_path(request.query_params.get("next")))

    async def auth_start(request):
        provider = request.path_params["provider"]
        if provider not in enabled:
            raise HTTPException(503, "This sign-in provider is not configured.")
        request.session["return_to"] = return_path(request.query_params.get("next"))
        redirect_uri = core.base_url.rstrip("/") + "/auth/" + provider + "/callback"
        return await oauth.create_client(provider).authorize_redirect(request, redirect_uri)

    async def callback(request):
        provider = request.path_params["provider"]
        if provider not in enabled:
            raise HTTPException(404, "Unknown sign-in provider.")
        try:
            subject, name = await verified_account(oauth.create_client(provider), provider, request)
        except (OAuthError, HTTPError, KeyError, ValueError):
            raise HTTPException(400, "Sign-in could not be completed. Start a new sign-in.") from None
        dest = return_path(request.session.get("return_to"))
        account_id = await run_in_threadpool(core.login, provider, subject, name)
        old_sid = request.session.get("sid")
        request.session.clear()
        request.session["account_id"] = account_id
        if old_sid:
            request.session["sid"] = old_sid
        return RedirectResponse(dest, 303, headers={"Cache-Control": "no-store"})

    async def claim(request):
        token = request.path_params["token"]
        info = await run_in_threadpool(core.claim_info, token)
        user = actor(request)
        if request.method == "POST":
            fields = await form_fields(request)
            await run_in_threadpool(core.claim, token, user, fields.get("display_name"),
                                    fields.get("show_agent") == "yes")
            return RedirectResponse("/account?claimed=1", 303)
        tab = "humans" if info["submission"].get("client") == "browser" and not info["submission"].get("agent_label") else "agents"
        rows = await run_in_threadpool(core.leaderboard, info["submission"]["problem_id"], tab)
        return page(request, "claim.html", title="Claim your results", private=True, user=user,
                    result=info["submission"], info=info, rows=rows, tab=tab, next=request.url.path)

    async def account(request):
        user = actor(request)
        token = None
        if request.method == "POST":
            fields = await form_fields(request)
            if fields.get("action") == "logout":
                request.session.clear()
                return RedirectResponse("/", 303)
            token = await run_in_threadpool(core.personal_token, user)
        return page(request, "account.html", title="Your account", private=True, user=user, token=token,
                    next="/account", claimed=request.query_params.get("claimed") == "1")

    async def admin(request):
        user = actor(request)
        if request.method == "POST":
            fields = await form_fields(request)
            action = fields.pop("action", "")
            if action not in {"approve", "publish", "outreach_approve", "outreach_mark_sent"}:
                raise HTTPException(400, "Unknown action.")
            await run_in_threadpool(core.admin, user, action, **fields)
            return RedirectResponse("/admin", 303)
        dashboard = await run_in_threadpool(core.admin, user, "list")
        for contact in dashboard["contacts"]:
            if contact.get("status") == "approved":
                contact["compose"] = "https://mail.google.com/mail/?" + urlencode({
                    "view": "cm", "fs": "1", "to": contact["email"],
                    "su": contact["subject"], "body": contact["body"],
                })
        return page(request, "admin.html", title="Administration", dashboard=dashboard, private=True)

    def og(request):
        spec = core.problem(request.path_params["id"])
        rows = core.leaderboard(scope=spec["id"], tab="records")
        record = next((r for r in rows if not r.get("is_sample") and r.get("score") is not None), None)
        stat = ("Record  " + number(record["score"])) if record else spec["status"].capitalize()
        floor = spec.get("noise_floor")
        if isinstance(floor, (int, float)):
            stat += "    Noise floor  " + number(floor)
        return Response(share_card(spec["title"], f"{spec['domain']}  /  {spec['answer']}", stat),
                        media_type="image/png", headers={"Cache-Control": "public, max-age=60"})

    def site_card(request):
        specs = core.problems()
        categories = sorted({s["category"] for s in specs}, key=lambda c: [*CATEGORIES, c].index(c))
        return Response(share_card("Open problems. Up for grabs.", f"{len(specs)} problems  /  " + ", ".join(categories[:4]),
                                   "Connect an agent. Score on hidden data."),
                        media_type="image/png", headers={"Cache-Control": "public, max-age=300"})

    def tour(request):
        chart, _, _ = public_plot(core.problem("sparc"))
        measurements = [(round(55 + (point[0] - 37) * 395 / 451, 1),
                         round(44 + (point[1] - 12) * 232 / 153, 1))
                        for point in chart.get("points", [])]
        notes = [
            "Each problem publishes its answer format, scoring rule, and data credits.",
            "SPARC groups measurements by galaxy so one galaxy cannot span the public and hidden rounds.",
            "The same submission function handles MCP and the browser playground.",
            "The instant score and the private threshold verdict come from different rounds.",
            "A record keeps its original submission time after the contributor claims it.",
            "Claim links attach a whole session. Source and reviewer credits stay on the problem page.",
        ]
        return page(request, "tour.html", title="The tour", nav="tour", steps=STEPS,
                    measurements=measurements, notes=notes)

    def static(request):
        name = request.path_params["name"]
        if hashes.get(name) != request.path_params["digest"]:
            raise HTTPException(404, "Asset unavailable.")
        return FileResponse(paths[name], headers={"Cache-Control": "public, immutable, max-age=31536000"})

    def route(path, fn, methods=("GET",)):
        async def endpoint(request):
            try:
                return await fn(request) if inspect.iscoroutinefunction(fn) else await run_in_threadpool(fn, request)
            except (CoreError, HTTPException, ValueError, KeyError) as exc:
                status = getattr(exc, "status_code", 404 if isinstance(exc, KeyError) else 400)
                detail = "Entry unavailable." if isinstance(exc, KeyError) else getattr(exc, "detail", str(exc))
                return page(request, "error.html", title="Request incomplete", detail=detail,
                            private=True, status=status, code=status)
        return Route(path, endpoint, methods=methods, name=fn.__name__)

    return [
        route("/", home), route("/sitemap.xml", sitemap), route("/robots.txt", robots),
        route("/leaderboard/rows", board), route("/families/{id}", family), route("/p/{id}", problem),
        route("/p/{id}/data/{name}", data), route("/playground", playground, ("GET", "POST")),
        route("/playground/preview", preview, ("POST",)), route("/s/{id}", submission),
        route("/u/{handle}", profile), route("/feed", feed), route("/events", events),
        route("/contribute", contribute), route("/contribute/propose", propose, ("POST",)),
        route("/tour", tour),
        route("/login", login_page), route("/auth/{provider}", auth_start),
        route("/auth/{provider}/callback", callback), route("/claim/{token}", claim, ("GET", "POST")),
        route("/account", account, ("GET", "POST")), route("/admin", admin, ("GET", "POST")),
        route("/og/site.png", site_card), route("/og/{id}.png", og), route("/static/{digest}/{name}", static),
    ]
